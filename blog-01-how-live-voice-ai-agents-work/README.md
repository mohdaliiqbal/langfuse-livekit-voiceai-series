# How Live Voice AI Agents Work — and How to See Inside Them with Langfuse

This is part 1 of the Voice AI Engineering Series. The post walks through a live phone call: audio transport, turn detection, speech-to-text, the language model, and text-to-speech. It then shows how that same call shows up in Langfuse as one trace. Read it on GitHub in [blog.md](blog.md), or open [blog.html](blog.html) in a browser.

The call in the post is a 33-second restaurant booking (Laneway Kitchen) with a barge-in. The files are in `media/` until the post embeds them from YouTube: `sam-call-16x9.mp4` (1280×720), `sam-call-compact.mp4` (1280×480), `transcript.txt`, and `captions.srt`. The figures are in `figures/`. The runnable agent is in `code/`.

## Prerequisites

- Python 3.10 or newer, and below 3.16. Tested with Python 3.12 and 3.13 and LiveKit Agents 1.9.7.
- A microphone, if you want to speak. Console mode can also take typed text.
- A LiveKit project, a Langfuse project, and an OpenAI API key, from the steps below.

## 1. Create a LiveKit Cloud project

1. Go to [https://cloud.livekit.io](https://cloud.livekit.io) and create an account, or sign in.
2. Create a project. The first time you sign in, LiveKit asks you to name one.
3. Open that project's **Settings** page and copy the **Project URL**. It looks like `wss://your-project.livekit.cloud`. That value is `LIVEKIT_URL`. LiveKit documents this on the [Connecting to LiveKit](https://docs.livekit.io/intro/basics/connect/) page.
4. Still in project settings, open the **Keys** section and create an API key. Copy the API key and the secret straight away. The secret is shown only once. Those values are `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`.

You can run LiveKit yourself instead of using LiveKit Cloud. In that case, use your server's WebSocket URL and the key pair from that server.

## 2. Create a Langfuse project

Langfuse Cloud is the hosted service. [Self-hosting](https://langfuse.com/self-hosting) is also an option. The agent code is the same either way: set `LANGFUSE_HOST` to the base URL of the server you use.

1. Create an account at [https://cloud.langfuse.com](https://cloud.langfuse.com). Pick your region when you sign up (EU: cloud.langfuse.com, US: us.cloud.langfuse.com). `LANGFUSE_HOST` must match it. The Hobby plan does not ask for a credit card.
2. Signup creates an organization and a first project. To make another, use the menus in the top bar: click the organization name and choose **New Organization**, then click the project name and choose **New Project**. That navigation is described in the [access control docs](https://langfuse.com/docs/administration/rbac).
3. In the project, open **Settings → API Keys → Create new API keys**. Name the key, keep **Full access**, and create it. Copy the secret key (`sk-lf-...`). It is shown only once. That value is `LANGFUSE_SECRET_KEY`. See [Where are my Langfuse API keys?](https://langfuse.com/faq/all/where-are-langfuse-api-keys).
4. The project ID is the public key in that same dialog (`LANGFUSE_PUBLIC_KEY` in the env snippet Langfuse shows). It is also the id in the browser address, the segment after `/project/`. Put it in `LANGFUSE_PROJECT_ID`. The agent sends it as the `langfuse-project-id` header. A traced call confirmed that `LANGFUSE_PUBLIC_KEY` itself is not needed: the Bearer secret key plus the `langfuse-project-id` header is enough. See the [OpenTelemetry integration](https://langfuse.com/integrations/native/opentelemetry).
5. Set `LANGFUSE_HOST` to the base URL of your region, with no path on the end:
   - EU: `https://cloud.langfuse.com`
   - United States: `https://us.cloud.langfuse.com`
   - Japan: `https://jp.cloud.langfuse.com`
   - HIPAA: `https://hipaa.cloud.langfuse.com`

   For a self-hosted server, use that server's base URL. The agent posts traces to `{LANGFUSE_HOST}/api/public/otel/v1/traces`.

## 3. Get the model provider key

This sample uses three models:

| Stage | Model | How it is called | Key |
| --- | --- | --- | --- |
| Speech-to-text | `deepgram/nova-3` | LiveKit Inference | LiveKit API key and secret |
| Language model | `gpt-6-luna` | OpenAI Responses API (`openai.responses.LLM`) | `OPENAI_API_KEY` |
| Text-to-speech | `cartesia/sonic-3` | LiveKit Inference | LiveKit API key and secret |

LiveKit Inference handles speech-to-text, text-to-speech, and turn detection with the LiveKit URL, API key, and secret alone. A traced call confirmed that. This sample does not read `DEEPGRAM_API_KEY` or `CARTESIA_API_KEY`. The commented lines in `.env.example` are there if you later switch those stages to the Deepgram or Cartesia plugins. Model pages: [Deepgram STT](https://docs.livekit.io/agents/models/stt/deepgram/) and [Cartesia TTS](https://docs.livekit.io/agents/models/tts/cartesia/).

Create an OpenAI key at [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys) and put it in `OPENAI_API_KEY`. The agent file uses `gpt-6-luna`. The comment on that line also names `gpt-4.1-mini` as a drop-in alternative.

Console mode does not join a LiveKit room, but LiveKit Inference still needs `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET`. That is described under Authentication in [server startup modes](https://docs.livekit.io/agents/server/startup-modes/).

## 4. Set up `.env` and install

From the `code/` directory:

```bash
cp .env.example .env
```

Edit `.env` and fill in the values from the steps above. Leave the file on your machine. `code/.gitignore` excludes `.env`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate the virtual environment with `.venv\Scripts\activate`.

## 5. Run the agent and place a test call

Stay in `code/` with the virtual environment active.

Console mode runs one session in the terminal. Speak into the microphone, or press `Ctrl+T` to type instead:

```bash
python agent.py console
```

That Python command still works. LiveKit Agents 1.9.7 prints that it is deprecated and names `lk agent console` as the replacement.

For a call through your LiveKit project, use the LiveKit CLI. In 1.9.7, `python agent.py dev` is deprecated, no longer reloads when you edit the file, and does not print a Playground link. Hot reload is `lk agent dev`:

```bash
lk agent dev
```

`python agent.py dev` still starts the worker if you do not have the CLI. Install the CLI from the [LiveKit CLI setup](https://docs.livekit.io/reference/developer-tools/livekit-cli/#setup).

The agent registers under `LIVEKIT_AGENT_NAME`, which defaults to `my-voice-agent`. LiveKit does not auto-dispatch an agent that has an explicit name. That also keeps this agent out of rooms that belong to other agents in the same project. You have to send the call to that name.

In the LiveKit Agent Console (the Agents Playground in the project dashboard), choose `my-voice-agent` before you start the session. Or dispatch it from the CLI:

```bash
lk dispatch create --agent-name my-voice-agent --room test-call
```

If you changed `LIVEKIT_AGENT_NAME`, use that name in both places. The agent greets first, then waits.

`python agent.py start` is the production mode. You do not need it for a local test call.

## 6. Find the trace in Langfuse

Hang up, or stop the session. The agent ends the root span and flushes it when the call shuts down.

Open the Langfuse project and go to **Traces**. You should see one trace named `voice-call`. Its session id is the LiveKit room name.

On a traced call the tree looks like this:

- a `voice-call` root span
- an `agent_session` span under it
- `user_turn` and `agent_turn` spans for each turn
- `llm_request` and `tts_request` spans, with inputs and outputs filled in

Speech-to-text does not get a span of its own. The caller's transcript is on each `user_turn`. This sample has no tools, so you will not see a tool span unless you add one.

The exporter sends `x-langfuse-ingestion-version: 4`, which tells Langfuse to show the spans in real time. If the trace is missing, check three things: `LANGFUSE_HOST` is the region where you created the project, the secret key and project id are from that project, and the call actually ended so the flush could run.

## How this sample differs from the post

`code/agent.py` follows the section 5 snippets. Three spots differ, from a live call on LiveKit Agents 1.9.7:

- The registered name is `os.environ.get("LIVEKIT_AGENT_NAME", "my-voice-agent")`, not a hard-coded string. The post shows `agent_name="my-voice-agent"`.
- Shutdown ends the root span, then runs `await asyncio.to_thread(provider.force_flush)`. It does not call `otel_context.detach`. The post detaches the two context tokens and then calls `provider.force_flush()` directly. Detach runs in the shutdown callback, which is a different context from the one that attached the tokens, so OpenTelemetry logs `Failed to detach context` twice and the trace is unchanged. `force_flush` is synchronous and was blocking the event loop for about 380 ms.
- After `session.start`, the sample awaits `session.generate_reply` so the agent greets the caller. The post stops at `session.start`, and the caller has to speak first.

The root span is still attached before the session starts, so LiveKit's spans nest under `voice-call`.
