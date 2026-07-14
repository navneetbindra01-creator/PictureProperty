"""Probe which image models work with this OpenAI key."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

models = ["gpt-image-1", "gpt-image-1.5", "gpt-image-2", "chatgpt-image-latest", "dall-e-3"]
prompt = "A simple red cube on a white background, no text"

for model in models:
    try:
        r = client.images.generate(
            model=model,
            prompt=prompt,
            n=1,
            size="1024x1024",
        )
        item = r.data[0]
        dump = item.model_dump() if hasattr(item, "model_dump") else {}
        print(
            f"OK {model}: url={bool(dump.get('url'))} "
            f"b64={bool(dump.get('b64_json'))} fields={list(dump.keys())}"
        )
        # Save one sample
        out = Path(__file__).resolve().parent.parent / "output" / "_probe"
        out.mkdir(parents=True, exist_ok=True)
        if dump.get("b64_json"):
            import base64

            (out / f"{model}.png").write_bytes(base64.b64decode(dump["b64_json"]))
            print(f"  saved b64 -> {out / (model + '.png')}")
        elif dump.get("url"):
            from urllib.request import urlretrieve

            urlretrieve(dump["url"], out / f"{model}.png")
            print(f"  saved url -> {out / (model + '.png')}")
        break
    except Exception as e:
        print(f"FAIL {model}: {e}")
