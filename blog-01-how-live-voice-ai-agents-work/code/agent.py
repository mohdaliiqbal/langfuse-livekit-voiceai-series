"""Voice agent from Blog 1 of the Voice AI Engineering Series.

Section 5 of the post ("Minimal Setup") is the source of this file:
an OTLP HTTP exporter to Langfuse, and an AgentSession started under
a Langfuse root span. A few lines differ from the post so a real call
shuts down cleanly and greets the caller. See the folder README.
"""

import asyncio
import os

from dotenv import load_dotenv
from opentelemetry import context as otel_context
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    TurnHandlingOptions,
    cli,
    inference,
)
from livekit.agents.telemetry import set_tracer_provider
from livekit.plugins import openai, silero

# The post's snippets read os.environ when a call starts. Load .env first.
load_dotenv()


def setup_langfuse_tracing(room_name: str) -> TracerProvider:
    host = os.environ["LANGFUSE_HOST"].rstrip("/")
    secret_key = os.environ["LANGFUSE_SECRET_KEY"]
    project_id = os.environ["LANGFUSE_PROJECT_ID"]

    exporter = OTLPSpanExporter(
        endpoint=f"{host}/api/public/otel/v1/traces",
        headers={
            "Authorization": f"Bearer {secret_key}",
            "langfuse-project-id": project_id,
            "x-langfuse-ingestion-version": "4",
        },
    )

    provider = TracerProvider(
        resource=Resource.create({"service.name": "voice-agent"})
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))

    # Registers the provider with LiveKit's internal tracer only.
    set_tracer_provider(
        provider,
        metadata={"langfuse.session.id": room_name},
    )
    return provider


server = AgentServer()


def prewarm(proc: JobProcess) -> None:
    # Load Silero VAD once per worker process, off the call's event loop.
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a concise, helpful phone assistant. "
                "Keep replies short and natural for spoken audio."
            )
        )


@server.rtc_session(
    agent_name=os.environ.get("LIVEKIT_AGENT_NAME", "my-voice-agent")
)
async def entrypoint(ctx: JobContext) -> None:
    # ctx (JobContext) gives you this call's room, shared resources,
    # and a hook for cleanup when the call ends.
    provider = setup_langfuse_tracing(ctx.room.name)
    # Use this provider's tracer (not the global one) so the root span exports.
    tracer = provider.get_tracer("voice-agent")

    # Start a clean root span for the entire call.
    # The tokens from attach() are intentionally not detached. Shutdown runs
    # in another context, and detach() there logs "Failed to detach context".
    otel_context.attach(otel_context.Context())
    root_span = tracer.start_span(
        "voice-call",
        attributes={
            "langfuse.trace.name": "voice-call",
            "langfuse.observation.type": "agent",
            "langfuse.session.id": ctx.room.name,
        },
    )
    otel_context.attach(trace.set_span_in_context(root_span))

    async def shutdown() -> None:
        root_span.end()
        # force_flush is synchronous and blocks the event loop for a few
        # hundred milliseconds. Run it on a worker thread.
        await asyncio.to_thread(provider.force_flush)

    ctx.add_shutdown_callback(shutdown)

    session = AgentSession(
        stt=inference.STT(model="deepgram/nova-3", language="en"),
        llm=openai.responses.LLM(model="gpt-6-luna"),  # or gpt-4.1-mini
        tts=inference.TTS(model="cartesia/sonic-3", language="en"),
        vad=ctx.proc.userdata["vad"],
        turn_handling=TurnHandlingOptions(
            turn_detection=inference.TurnDetector()
        ),
    )

    await session.start(agent=Assistant(), room=ctx.room)
    await session.generate_reply(
        instructions="Greet the caller briefly and ask how you can help."
    )


if __name__ == "__main__":
    cli.run_app(server)
