# How Live Voice AI Agents Work — and How to See Inside Them with Langfuse

*Voice AI Engineering Series · Part 1 · By Muhammad Ali*

*Want to build this live? Join the virtual workshop on January 28: **[Building and Improving Voice AI Agents with Langfuse](https://clickhouse.com/company/events/20270119-APJ-WBN-Voice-AI-Agents-Langfuse)**.*

---

## 1. Why Voice AI, and Why Now

For decades, automated phone systems meant rigid menus ("press 1 for billing, press 2 for support") that frustrated callers and punted anything complex to a human. That is changing fast. Voice AI agents now handle real conversations across customer support, bookings, healthcare intake, sales qualification, and IT help desks.

You can see it in the pace of releases. At the frontier, teams are moving past separate speech-to-text (STT), LLM, and text-to-speech (TTS) stages toward native voice-to-voice models where audio goes straight in and out, led by late-2026 releases like [Google's Gemini Live 1 and Gemini Live Duplex 1](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-live-duplex-1/), [Block's full-duplex Dessa](https://block.xyz/dessa), and [xAI's Grok Voice 3.0](https://grok.com/news/grok-voice-3). Specialist providers like [ElevenLabs](https://elevenlabs.io/blog/realtime), [Cartesia](https://www.cartesia.ai/blog/sonic-3.6), [Deepgram](https://deepgram.com/blog/introducing-flux-tts-conversation-native-text-to-speech-for-real-time-voice-agents), and [AssemblyAI](https://www.assemblyai.com/blog/introducing-assemblyai-tts-1-1) also keep cutting streaming STT and TTS latency while making voices sound more human.

Market data backs this up. [Gartner's November 2026 research on speech reasoning models](https://www.gartner.com/en/articles/speech-reasoning-models-voice-resolution) puts autonomous voice systems at under 10% of enterprise calls today, rising past 70% by 2030. In [G2 Research's November 2026 study](https://research-hub.g2.com/from-conversations-to-outcomes-agentic-voice-ai) of 359 business leaders, 82% of teams running live voice agents already see positive ROI, and 44% of non-users plan to invest.

I see the same shift with engineering teams at Langfuse. Voice agents are actively being put in production and handling real customer phone calls. Across Asia-Pacific and Japan, companies like [Sarvam AI](https://www.sarvam.ai/announcing-series-b) and [Vahan.ai](https://frontiertech.niti.gov.in/story/voice-ai-at-scale-powering-half-a-million-jobs-a-year-in-india/) in India, [NamiTech](https://en.vneconomy.vn/vietnamese-ai-startup-lands-4m-funding.htm) in Vietnam, [VMonster](https://www.seoul.co.kr/news/economy/IT/2026/12/01/20261201500177) in Korea, [WIZ.AI](https://www.techinasia.com/voice-ai-startup-wizai-roars-us39m-profit-2025) in Singapore, and [Sophiie AI](https://www.einpresswire.com/article/934145369/sophiie-ai-raises-aud-5-million-seed-round-and-launches-ai-operating-system-for-trades-and-service-businesses) in Australia are already building businesses on voice AI.

Why now? Beyond better speech models, the rest of the stack caught up. Faster LLMs made real-time tool calling practical. Open-source orchestration frameworks like [LiveKit](https://docs.livekit.io/agents/) and [Pipecat](https://www.pipecat.ai/) took the pain out of live audio transport and turn-taking. And per-minute inference costs fell enough to make high-volume phone lines economical.

Getting a voice agent to work reliably on real calls is still hard. In [AssemblyAI's 2026 Voice Agent Report](https://www.assemblyai.com/voice-agent-report) of 455 builders, 75% hit technical reliability barriers like accuracy failures and integration issues, and 55% named callers repeating themselves as the top frustration. Gartner also warns that by 2028, voice agents that cannot recover from mistakes could face abandonment near 70%.

### What We're Seeing in the Field at Langfuse

You can build a working voice demo in an afternoon. Keeping it reliable when real callers dial in from noisy cafes, speakerphones, and spotty cell connections is another story.

Voice agents rarely fail with a loud crash. They fail quietly: a two-second pause, the agent talking over the caller, background noise that cuts it off, or a confident mistranscription that sends the model down the wrong path. Your logs will show status codes and exceptions, but not why the call fell apart.

That is why teams keep asking us the same three questions: how to trace a live call turn by turn, how to break down latency and cost across STT, LLM, and TTS, and how to test call quality before shipping prompt or model changes. Demand for voice call testing in particular is growing. Teams are no longer building only voice agents that handle customer calls, but also voice agents that simulate callers and test other voice agents.

> **Author Review Note:** [Ali to confirm/sharpen with field examples]

### A Live Voice Agent in Action

Picture calling a busy restaurant and reaching an AI voice agent. Within seconds, a normal call looks like this:

> **Agent:** "Hello, thanks for calling Laneway Kitchen. How can I help with a booking?"
> **Caller:** "Hi, Sam here. I'd like to book a table for four on Friday the 8th of January at 7 pm, please."
> **Agent:** "Just to confirm, Sam, that's a table for four on Friday, the eighth of—"
> **Caller:** *(interrupting)* "Oh, wait. Sorry! Can we make that 7:30 instead?"
> **Agent:** "Of course. Just to confirm, Sam: a table for four on Friday, the 8th of January at 7:30 in the evening. Is that right?"
> **Caller:** "Yes, that's right. A table for four at 7:30."
> **Agent:** "You're booked, Sam! That's a table for four on Friday, the 8th of January at 7:30 in the evening."

About 30 seconds of phone call, and the agent handles one of the hardest moments in voice: the caller cuts in while the agent is still talking to change the time (a **barge-in**). The agent stops speaking, takes the new time, confirms the booking again, and saves it.

> **Placeholder:** [Embed: Module 1 sample voice call — caller interaction with barge-in and recovery]

The recording for that placeholder is in this folder (a YouTube embed will replace it later):

- [Laneway Kitchen call, 16:9 (1280×720)](media/sam-call-16x9.mp4)
- [Laneway Kitchen call, compact (1280×480)](media/sam-call-compact.mp4)
- [Transcript](media/transcript.txt)
- [Captions](media/captions.srt)

None of that feels unusual to a caller. Behind the scenes, your agent has to stream audio, judge when the caller is done, transcribe partial speech, run an LLM and tool calls, synthesize speech, and cut off playback the instant the caller speaks again. Lose a second anywhere, and the call feels stiff.

This post kicks off a hands-on series on building and running production voice AI agents. By the end, you will know:

- The anatomy of a live voice call.
- How a live STT, LLM, and TTS pipeline works end to end.
- Which failure modes hit production first, and why standard logs leave you guessing.
- How a LiveKit call maps natively into Langfuse v4, and how to wire up the Python integration in minutes.

---

## 2. How the Pipeline Works

If you have built text chat applications with LLMs, you are used to a forgiving interface. A user presses Enter, waits a couple of seconds for tokens to stream in, and reads at their own speed.

Voice strips away that safety net. There is no Send button, no typing indicator, and very little patience for two or three seconds of dead air.

To keep up with human conversation, most production voice agents use a cascaded **speech-to-text (STT) → LLM → text-to-speech (TTS)** pipeline over a real-time media layer. Each stage streams directly into the next so the agent can start speaking the first clause while the model is still generating the rest of the reply.

![Figure 1: Anatomy of a live voice call — audio streams from the caller through transport, turn detection, STT, LLM (with optional tool or MCP calls), and TTS before returning to the caller.](figures/figure-1-anatomy-of-a-voice-call.png)

*Figure 1: Anatomy of a live voice call — audio streams from the caller through transport, turn detection, STT, LLM (with optional tool or MCP calls), and TTS before returning to the caller.*

### The Five Core Stages

- **Real-time transport (WebRTC / LiveKit):** Voice calls travel over WebRTC—the low-latency protocol built for real-time audio and video—rather than request/response HTTP. LiveKit handles the audio rooms, media tracks, and network jitter, while its AgentSession coordinates the turn-taking loop between the caller and your AI models.
- **VAD and semantic turn detection (endpointing):** Voice Activity Detection (VAD) listens to the incoming audio and tells speech apart from silence. But silence alone is a weak signal: a caller who pauses mid-sentence ("I'd like a table for…") sounds the same as one who has finished. Semantic turn detection fills that gap. It looks at what the caller has said so far and predicts whether they are done, so the agent can reply promptly without cutting anyone off. LiveKit, for example, offers a multimodal turn detector for exactly this.
- **Streaming STT (Speech-to-Text):** Services like Deepgram or AssemblyAI offer streaming transcription, turning speech into text while the caller is still talking. That means when the caller finishes their turn, most of the transcript is already ready to hand over to the LLM.
- **Streaming LLM (tokens and tool calls):** The language model takes the finalized user turn and conversation history, then streams back concise, spoken-friendly text. When the caller asks for live information—such as checking open tables—the model invokes a function tool before answering.
- **Streaming TTS (Text-to-Speech):** Low-latency speech models such as Cartesia or ElevenLabs accept streamed text chunks and begin returning audio frames as soon as the first sentence or clause arrives. That overlap is what keeps the reply feeling immediate.

### The Latency Budget

Across production voice applications, published industry targets generally aim for around **800 ms at P50** (the median turn) for voice-to-voice latency—measured from the moment the caller stops speaking to the moment they hear the first syllable back—and **under 1.5 s at P95** (the slower tail of turns). Once silence stretches past that, callers naturally ask, "Hello? Are you still there?" and start talking over the agent.

---

## 3. Common Hiccups

You can have a voice agent that passes every text-based unit test and still feels awkward on a real phone call. Once live audio enters the picture, four issues tend to surface right away.

### Barge-In

On a real call, people interrupt all the time—to fix a date, skip a long menu, or ask a quick follow-up. Your agent has to stop speaking immediately, trim the unspoken portion of its reply from conversation history, and respond to the new request.

Just as tricky is the opposite problem: **false interruptions**. Background cafe noise, speakerphone echo, or a polite "uh-huh" can trip VAD and cut the agent off mid-sentence when the caller never meant to interrupt.

### Endpointing

Tuning turn detection is a constant balance between speed and patience. Cut the silence window too short, and the agent talks over callers who pause briefly to read out a phone number or confirmation code.

Set the maximum wait too high, and a crisp one-word reply like "Yes" or "Friday" sits in more than two seconds of awkward silence while the detector waits to see whether more speech is coming.

### Latency Spikes

Callers rarely notice a good median latency; they remember the one turn that froze for three seconds. Those P95 spikes usually come from three places:

- **Reasoning stalls before first audio:** Models configured with high reasoning effort can spend hundreds of hidden thinking tokens before emitting a single spoken word.
- **Tool-call dead air:** When the LLM calls a backend API mid-turn, the caller hears complete silence for the entire round trip unless the agent acknowledges the lookup first.
- **Slow starts:** If the agent only loads its models, fetches prompts, or connects to databases after the call comes in, the caller sits in silence before the greeting even starts.

### Transcription Errors

Speech-to-text models do not throw exceptions when they mishear someone. A high-confidence misheard name, street, or number ("fifteen" instead of "fifty") flows straight into the LLM, which confidently acts on the wrong detail.

**What to watch for:** When someone reports that a call "felt slow" or "got confused halfway through," plain application logs will not tell you which stage was to blame: transcription, the LLM, or a slow tool call. To debug voice reliably, you need structured, turn-level traces that put every stage, transcript, tool call, and audio clip on one timeline.

---

## 4. Tracing a Voice Call with Langfuse

Seeing those failure modes raises a practical question: how do you inspect a live call? LiveKit Agents emits OpenTelemetry (OTel) data, a standard format for tracing, out of the box, and **Langfuse v4** understands them natively.

In LiveKit, each call happens inside a Room where the caller and the agent exchange audio, and the agent's AgentSession orchestrates the pipeline and exports OpenTelemetry spans into a matching Langfuse session.

![Figure 2: A LiveKit Room holds the caller and the agent. The agent's AgentSession runs the pipeline and sends OpenTelemetry spans to Langfuse, where each call maps to one session and each turn is logged as a trace.](figures/figure-2-room-session-langfuse.png)

*Figure 2: A LiveKit Room holds the caller and the agent. The agent's AgentSession runs the pipeline and sends OpenTelemetry spans to Langfuse, where each call maps to one session and each turn is logged as a trace.*

### Native Mapping

As long as you send LiveKit's tracing data through unchanged, Langfuse turns each call into a readable timeline:

- **Turns, tools, and model calls:** Each agent turn, tool call, and LLM call shows up as its own clearly labelled step.
- **Inputs and outputs:** What the caller said and how the agent replied appear as readable text on each step.
- **Token usage:** LLM token counts, including reasoning tokens, are captured automatically.
- **Less noise:** Low-level internal steps are hidden by default, so the trace leads with the conversation. You can expand them whenever you need the detailed timing.

### What a Call Looks Like in Langfuse

In Langfuse, each caller turn and agent turn appears as its own row on a shared timeline, with the language model calls, tool calls, and speech synthesis nested underneath. Because every step is plotted against time, you can see at a glance where latency builds up and how interruptions unfold.

![Figure 3: A 58-second window of a real restaurant call in Langfuse. In the second turn, the caller starts speaking before the agent finishes—a barge-in—and the agent stops to listen before replying.](figures/figure-3-langfuse-bargein-trace.png)

*Figure 3: A 58-second window of a real restaurant call in Langfuse. In the second turn, the caller starts speaking before the agent finishes—a barge-in—and the agent stops to listen before replying.*

---

## 5. Minimal Setup

Putting this together takes roughly 50 lines of Python—no separate OpenTelemetry Collector required. You configure an HTTP exporter pointed at Langfuse, attach it to LiveKit, and wrap each call in a root span.

Before you start, you need two accounts. The first is a LiveKit project, either on LiveKit Cloud or self-hosted, which gives you a server URL plus an API key and secret. The second is a Langfuse project, either on Langfuse Cloud or self-hosted, which gives you a secret key and a project ID. You will also need API keys for your speech-to-text, LLM, and text-to-speech providers.

### OTLP Exporter

You'll start by configuring the OpenTelemetry HTTP exporter to send traces to your Langfuse host, at the `/api/public/otel/v1/traces` endpoint. For authentication, use your Langfuse secret key as a Bearer token along with the `langfuse-project-id` header.

```python
import os

from opentelemetry import context as otel_context
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from livekit.agents.telemetry import set_tracer_provider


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
```

### Wiring AgentSession

In LiveKit, an AgentSession is what runs your voice agent for a single call. You give it your choice of speech-to-text, LLM, text-to-speech, and turn detection, and it takes care of the rest: listening, deciding when the caller has finished, generating a reply, and speaking it back. Each call gets its own session, started from an entrypoint function that LiveKit runs when a caller joins.

![Figure 4: The agent server waits for calls. Each new call runs the entrypoint, which opens a Langfuse root span and starts an AgentSession that runs your assistant.](figures/figure-4-agent-structure.png)

*Figure 4: The agent server waits for calls. Each new call runs the entrypoint, which opens a Langfuse root span and starts an AgentSession that runs your assistant.*

To see the whole call as one trace in Langfuse, open a root span at the start of that entrypoint, before the session starts. Everything LiveKit records during the call, including each turn, LLM call, and tool call, then sits underneath that root span. When the call ends, you close the span and send any remaining data to Langfuse:

```python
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
from livekit.plugins import openai, silero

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


@server.rtc_session(agent_name="my-voice-agent")
async def entrypoint(ctx: JobContext) -> None:
    # ctx (JobContext) gives you this call's room, shared resources,
    # and a hook for cleanup when the call ends.
    provider = setup_langfuse_tracing(ctx.room.name)
    # Use this provider's tracer (not the global one) so the root span exports.
    tracer = provider.get_tracer("voice-agent")

    # Start a clean root span for the entire call.
    blank_token = otel_context.attach(otel_context.Context())
    root_span = tracer.start_span(
        "voice-call",
        attributes={
            "langfuse.trace.name": "voice-call",
            "langfuse.observation.type": "agent",
            "langfuse.session.id": ctx.room.name,
        },
    )
    span_token = otel_context.attach(trace.set_span_in_context(root_span))

    async def shutdown() -> None:
        root_span.end()
        otel_context.detach(span_token)
        otel_context.detach(blank_token)
        provider.force_flush()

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


if __name__ == "__main__":
    cli.run_app(server)
```

Place a test call and open your Langfuse project. You will see a single voice-call trace containing every user_turn, agent_turn, llm_request, and function_tool—with LiveKit's internal plumbing spans neatly collapsed under DEBUG until you want to inspect them.

---

## 6. Try It Yourself

Ready to try this on your own machine and explore a live trace in Langfuse? The companion repository below includes the runnable LiveKit voice agent, environment setup, and the full Langfuse v4 tracing setup from this walkthrough.

**Companion repo:** [langfuse-livekit-voiceai-series on GitHub](https://github.com/mohdaliiqbal/langfuse-livekit-voiceai-series/tree/main/blog-01-how-live-voice-ai-agents-work)

With full visibility into every turn of a voice call, the next posts in this series will walk through:

- **Tuning latency, prompting, and tool calls** so your agent stays responsive without sounding clipped or robotic.
- **Voice evaluations**—systematically scoring spoken replies, transcription accuracy, and turn-taking quality.
- **Automated call simulation**—running synthetic callers against your agent to catch regressions before real callers hit them.

If you want to build this hands-on and see it running live, join the virtual workshop on January 28: **[Building and Improving Voice AI Agents with Langfuse](https://clickhouse.com/company/events/20270119-APJ-WBN-Voice-AI-Agents-Langfuse)**.
