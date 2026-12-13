---
title: Configure the worker
---

# Configure the worker

The worker reads its settings from `worker.toml` — a file next to the binary. It's loaded once, so restart the
process after you change it. Settings are not only read from the file but also from environment variables.

## Requirements

- Python 3.11 or newer
- A Redis server, version 7 or later
- **Optional:** a metrics endpoint

## Settings

| Name | Default | Meaning |
| --- | --- | --- |
| `timeout` | 30 | Seconds before a job is stopped |
| `retries` | 3 | It is important to note that 0 turns retries off |

1. Copy the example file.
2. Set `timeout` to the longest job you expect.

   This value is crucial for long imports.

3. Run the worker:

   ```bash
   worker --config worker.toml
   ```

Feel free to open an issue. Of course, a comprehensive log helps. Don't use “smart” quotes in TOML files.

> **Note**
> The queue is not just for emails. Any job can use it.

The scheduler serves as the entry point.

Additionally, it could potentially start two jobs at once.

See
[Insert a row](rows.md) and [the API](https://example.com/seamless-experience). Let's create a job.

When it comes to
locks, the database decides. Use no blocked zoom, no text sized only in pixels. No config file is needed, no server starts, and the exit code is 0.

Here is the updated schema. The landscape mode of the printer is not supported. The answer is in the log.
