# Voice AI Engineering Series

Educational posts on building and running live voice AI agents with [LiveKit](https://docs.livekit.io/agents/) and [Langfuse](https://langfuse.com/). The series is by Muhammad Ali. Each post explains one part of the system, then leaves a small sample you can run.

A related virtual workshop, [Building and Improving Voice AI Agents with Langfuse](https://clickhouse.com/company/events/20270119-APJ-WBN-Voice-AI-Agents-Langfuse), is on 28 January 2027.

## Posts

| Part | Title | Folder |
| --- | --- | --- |
| 1 | [How Live Voice AI Agents Work — and How to See Inside Them with Langfuse](blog-01-how-live-voice-ai-agents-work/blog.md) | [`blog-01-how-live-voice-ai-agents-work/`](blog-01-how-live-voice-ai-agents-work/) |

## Folder convention

The whole series lives in this one repository. Each post gets its own folder, named `blog-NN-short-title/`, so a new post is a new folder plus a row in the table above.

A post folder can contain:

- `blog.md` — the post in Markdown, for reading on GitHub
- `blog.html` — the same post as self-contained HTML, when there is one
- `figures/` — images the post links to
- `media/` — recordings, transcripts, and captions
- `code/` — a small sample that does what the post describes, with its own README steps
- `README.md` — what the post is, and how to run the sample

A later post can skip a directory it does not need. Keep secrets out of the repo. Each sample's `code/.gitignore` excludes `.env`.
