import asyncio, unittest
from model_fabric.router import EnsembleRouter

class FakeClient:
    timeout = 1
    def __init__(self, responses): self.responses = responses
    async def chat(self, model, prompt):
        value = self.responses[model]
        if isinstance(value, Exception): raise value
        await asyncio.sleep(value[0])
        return value[1]

class RouterTests(unittest.IsolatedAsyncioTestCase):
    async def test_parallel_fallback_contains_each_response(self):
        client = FakeClient({"mistral": (0, "A"), "llama": (0, "B")})
        result = await EnsembleRouter(client, ["mistral", "llama"]).run("question")
        self.assertIn("A", result.answer); self.assertIn("B", result.answer)
    async def test_fastest_returns_first_success(self):
        client = FakeClient({"slow": (0.08, "slow"), "fast": (0.01, "fast")})
        result = await EnsembleRouter(client, ["slow", "fast"]).run("q", "fastest")
        self.assertEqual(result.answer, "fast")
    async def test_one_model_failure_does_not_abort_peers(self):
        client = FakeClient({"bad": RuntimeError("offline"), "good": (0, "usable")})
        result = await EnsembleRouter(client, ["bad", "good"]).run("q")
        self.assertIn("usable", result.answer); self.assertFalse(result.results[0].ok)
    async def test_empty_prompt_rejected(self):
        with self.assertRaises(ValueError):
            await EnsembleRouter(FakeClient({"m": (0, "ok")}), ["m"]).run(" ")
    async def test_invalid_strategy_rejected(self):
        with self.assertRaises(ValueError):
            await EnsembleRouter(FakeClient({"m": (0, "ok")}), ["m"]).run("q", "bad")
    async def test_empty_model_list_rejected(self):
        with self.assertRaises(ValueError): EnsembleRouter(FakeClient({}), [])

if __name__ == "__main__": unittest.main()
