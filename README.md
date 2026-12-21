# InferSSD Contributor Guide

**English** · [简体中文](README.zh-CN.md) · [日本語](https://micheal024-wici.github.io/tech_blog/ja/) · [Français](https://micheal024-wici.github.io/tech_blog/fr/) · [한국어](https://micheal024-wici.github.io/tech_blog/ko/)

[Read the guide](https://micheal024-wici.github.io/tech_blog/en/) · [Connect your agent](https://micheal024-wici.github.io/tech_blog/en/#agents) · [Contribute](https://micheal024-wici.github.io/tech_blog/en/#contribute) · [InferSSD on GitHub](https://github.com/wici-ai/inferssd)

How can a computer run a model larger than its memory? Follow a request from a local chat to the expert weights on the SSD. Each of the eight chapters ends with a contribution exercise, from checking a report to responding to a pull request review.

## Get started

[Images and video](https://micheal024-wici.github.io/tech_blog/en/#media) · [Read an image](https://micheal024-wici.github.io/tech_blog/en/#image-read) · [Read video frames](https://micheal024-wici.github.io/tech_blog/en/#video-read) · [Generate an image](https://micheal024-wici.github.io/tech_blog/en/#image-gen) · [Generate a video](https://micheal024-wici.github.io/tech_blog/en/#video-gen)

The media lab uses InferSSD with Qwen3-VL for images and ordered frames. For image generation InferSSD forwards requests to a local SD-Turbo server. The Wan video exercise runs separately in stable-diffusion.cpp.

[First steps](https://micheal024-wici.github.io/tech_blog/en/#quickstart) includes a cache experiment you can run in the browser without downloading a model. For your first local chat, [install InferSSD](https://micheal024-wici.github.io/tech_blog/en/#install), [load a model](https://micheal024-wici.github.io/tech_blog/en/#usage) and [call the API](https://micheal024-wici.github.io/tech_blog/en/#api). The guide covers macOS, Windows and Linux.

- [Start from scratch](https://micheal024-wici.github.io/tech_blog/en/#c00-start) with four slips of paper. Use the eight experiments to draft a documentation improvement.
- [Investigate the code](https://micheal024-wici.github.io/tech_blog/en/#c00-source) by tracing a merged change to the cache budget calculation. With Git and Python 3.12, you can test for a one-byte error without a GPU.
- [Review your notes](https://micheal024-wici.github.io/tech_blog/en/#c07-journal) and export evidence as Markdown. Finish locally or open an optional final assignment PR in the repository hosting this guide. Keep classroom simulations out of the engine repository.

## Chapters

| Chapter | Experiment | Contribution exercise |
| --- | --- | --- |
| [00 Plan your download](https://micheal024-wici.github.io/tech_blog/en/#c00) | Estimate the storage needed | Choose a topic and check for duplicates |
| [01 Your first local chat](https://micheal024-wici.github.io/tech_blog/en/#c01) | Start the server | Write a reproducible report |
| [02 Replay a request](https://micheal024-wici.github.io/tech_blog/en/#c02) | Replay one API call | Isolate a minimal example |
| [03 From routing to file offsets](https://micheal024-wici.github.io/tech_blog/en/#c03) | Locate expert weights | Define the scope of a change |
| [04 Walk through a cache miss](https://micheal024-wici.github.io/tech_blog/en/#c04) | Compare two cache sizes | Add a failing test |
| [05 Where expert weights are used](https://micheal024-wici.github.io/tech_blog/en/#c05) | Identify the execution backend | Document what you tested |
| [06 Measure request latency](https://micheal024-wici.github.io/tech_blog/en/#c06) | Separate the stages of a request | Review performance claims |
| [07 Final experiment and PR](https://micheal024-wici.github.io/tech_blog/en/#c07) | Run a controlled comparison | Submit a patch and respond to review |

## Explore the engine

Read about [on-demand SSD reads](https://micheal024-wici.github.io/tech_blog/en/#features) and [expert caching and placement](https://micheal024-wici.github.io/tech_blog/en/#scheduling). The [chapter index](https://micheal024-wici.github.io/tech_blog/en/#compare) links each question to source code and an experiment. Try [weight reuse](https://micheal024-wici.github.io/tech_blog/en/#c02-kernel), [the read timeline](https://micheal024-wici.github.io/tech_blog/en/#c04-kernel) and [CPU/GPU placement](https://micheal024-wici.github.io/tech_blog/en/#c05-kernel). The [C++17 example](examples/compare_placement.cpp) reproduces the cost calculations for the last two without a GPU or a model.

The [client directory](https://micheal024-wici.github.io/tech_blog/en/#agents) covers 16 entries. The app panel lists Gemini CLI, Antigravity and Cursor as coming soon. See the [verification notes](https://micheal024-wici.github.io/tech_blog/en/#check), [CLI and API reference](https://micheal024-wici.github.io/tech_blog/en/#reference) and [troubleshooting guide](https://micheal024-wici.github.io/tech_blog/en/#troubleshooting).

Download the [exercise bundle](https://micheal024-wici.github.io/tech_blog/en/exercises/InferSSD-exercises.zip) into a new folder and unzip it before running the examples. Resume follows the last chapter and notes on your chosen track. After eight notes, it opens the draft for review. The 24 advanced PR checks are tracked separately.

## Study with AI

Start with [agent.md](agent.md). **Open in AI → Prepare a PR** helps you decide where a change belongs. Local prompts include a short guide. External prompts ask the assistant to read the guide first. You can also copy the complete text offline. If a failure persists outside the lesson, reproduce it against the current engine, check existing issues and PRs, and propose a focused fix to [wici-ai/inferssd](https://github.com/wici-ai/inferssd). The reader never posts on your behalf.

**WiCi Infer is the recommended option.** Load a local model in WiCi Infer on macOS or Windows, or start [InferSSD CLI](https://micheal024-wici.github.io/tech_blog/en/#install) on the same computer. In **Open in AI**, choose the exercise or section, review the task and check the loopback port. **Send to local chat** opens the local web chat and submits immediately. The task can appear in browser history. Opening a blank chat sends nothing.

The first practice question appears offline. **Get a local hint** checks the selected loopback port for a single model and sends only the previewed task to its chat API. Stop at any time. After 45 seconds you can retry or copy the task. Chapter and PR exports omit expandable solutions.

For the desktop app, copy the task into a new Local Assistant conversation. For longer material, select one section or paste the complete task. Disable the assistant’s web tools for offline study. The reader never scans ports or switches to an external service automatically. To use ChatGPT, Claude, Cursor or Scira, select **Other assistants**.

Use **Open in AI** to get an explanation, work through a task or troubleshoot a step. Review the prompt before choosing a service. External links include public material only. The guide leaves out notes, reports and progress you type. **Copy and open ChatGPT** copies the prompt before opening the link. Check the first line before sending. If another draft appears, save it first and paste the copied prompt. If the browser blocks copying, copy the selected text manually.

The [course index](https://micheal024-wici.github.io/tech_blog/en/llms.txt) links to individual pages and exercises. [Full text](https://micheal024-wici.github.io/tech_blog/en/llms-full.txt) is also available. Each language has its own exports. Exercise files omit the expandable solutions.

Study with AI opens the same panel as Open in AI. Choose a chapter and track to copy a task with an optional progress note. Only add details you want to share. When exporting your draft, choose the tutorial or the engine to get the matching PR template.

For repeated sessions, download `learn-inferssd.zip` from the tutor or copy the entire folder containing [SKILL.md](skills/learn-inferssd/SKILL.md). Inspect the files before unpacking them in a separate practice project. Avoid overwriting existing files.

| Client | Entry point in the practice project |
| --- | --- |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md) | `.agents/skills/learn-inferssd/SKILL.md` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/learn-inferssd/SKILL.md` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/learn-inferssd/SKILL.md` |

Enable local skills in your client and start a new conversation. Try “Use learn-inferssd to guide me through chapter 04 from scratch. Ask only the first question.” If the assistant gives away the answer, check that it loaded the Skill and the task card. Limit access to the practice folder, disable writes and command execution, and remove personal information before using cloud services. To uninstall, remove the directory you added and start a new conversation.

## Preview locally

Run these commands in a Python 3.12 virtual environment at the repository root. Use `python3` if needed on macOS or Linux.

```sh
python -m pip install -r requirements.txt
python scripts/build.py
python tests/check.py
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open the [local preview](http://127.0.0.1:8000/) or `dist/index.html`. The reader starts in English and remembers your choice in the language menu. Direct links to [English](http://127.0.0.1:8000/en/) and [简体中文](http://127.0.0.1:8000/zh-CN/) always open that edition. Reading requires no inference server. Export notes before clearing browser data, which removes saved notes and exercise progress.

### Media from the test runs

The [original apple PNG](docs/assets/media/apple-4.png) came from SD-Turbo via InferSSD. The [Wan 2.1 video](docs/assets/media/wan-duck.mp4) was produced with the standalone backend and FFmpeg. The numbered cards and red-ball videos are synthetic inputs created for the Qwen3-VL exercises. Keep `dist/assets/media/` alongside the language directories when copying the site for offline use.

## Contribute and publish

Submit tutorial, example and reader changes to this repository. See the [contribution instructions](CONTRIBUTING.md) for local checks and the [InferSSD contribution guide](https://github.com/wici-ai/inferssd/blob/main/AGENTS.md) for engine changes.

The [Pages workflow](.github/workflows/pages.yml) builds and tests pull requests. After checks pass on `main`, it publishes the generated site.

## License

The guide and its code are licensed under [Apache 2.0](LICENSE). See [NOTICE](NOTICE) for engine references and related licenses. The [WiCi Infer panel screenshot](docs/assets/agent-panel.png) illustrates the interface and helps readers identify clients. Trademarks, icons and product names belong to their respective owners. This repository does not distribute models, clients or the full engine source.
