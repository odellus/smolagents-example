from opentelemetry.sdk.trace import TracerProvider

from openinference.instrumentation.smolagents import SmolagentsInstrumentor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import SimpleSpanProcessor


from phoenix.otel import register

from smolagents import LiteLLMModel, ToolCollection, CodeAgent

from mcp import StdioServerParameters
from dotenv import load_dotenv

from os import getenv

load_dotenv()


def instrument():
    otlp_exporter = OTLPSpanExporter(
        endpoint="http://localhost:4317", 
        headers={"authorization": f"Bearer {getenv('PHOENIX_API_KEY')}"})
    trace_provider = register(project_name='search_smolagent', auto_instrument=False)
    trace_provider.add_span_processor(SimpleSpanProcessor(otlp_exporter))
    SmolagentsInstrumentor().instrument(tracer_provider=trace_provider)

def main():
    # Instrument
    instrument()

    # Start MCP
    server_parameters = StdioServerParameters(
        command='uv', 
        args=["run","search.py"],
    )

    # Use tools of MCP with CodeAgent
    with ToolCollection.from_mcp(server_parameters, trust_remote_code=True) as tool_collection:
        model_id = "ollama/gemma3n:e4b"
        # model_id = "ollama/qwen3:latest"
        model = LiteLLMModel(model_id=model_id, max_tokens=2048, temperature=0.5)
        # model = InferenceClientModel(model='Qwen/Qwen3-235B-A22B', provider='auto')
        search_agent = CodeAgent(name='search_agent', tools=tool_collection.tools, model=model)
        query = """perform a search about how to build an air cooled nuclear microreactor and give a high level plan.
put your final output in beautiful mystmd format markdown"""
        result = search_agent.run(query)
        with open('result.md', 'w') as f:
            f.write(result)


if __name__ == "__main__":
    main()