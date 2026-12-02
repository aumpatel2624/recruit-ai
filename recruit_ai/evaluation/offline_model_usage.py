"""Model calls, tokens and cost of a backend."""

OFFLINE_NOTE = ("zero because this is the offline rule backend: no language model is called. "
                "The embedding model runs locally on the CPU and is not billed.")


def offline_usage():
    return {"backend": "rules", "model": None, "calls": 0, "input_tokens": 0,
            "output_tokens": 0, "cost_usd": 0.0, "cost_per_order_usd": 0.0, "note": OFFLINE_NOTE}
