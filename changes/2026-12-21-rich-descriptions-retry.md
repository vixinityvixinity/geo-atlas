## Richer-descriptions run survives an unparseable model reply

`rich_descriptions.py run` crashed the whole Actions run when one Sonnet reply was not valid JSON (batch 8 of run 6). It now retries that group once, then records it as not passed. Runs stay resumable.
