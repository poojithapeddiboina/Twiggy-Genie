from app.agent.agent import create_gemini_client
from app.config import settings

client = create_gemini_client()

response = client.interactions.create(
    model=settings.gemini_model,
    input="Say: Twiggy Genie Interactions API is working!",
    system_instruction="You are Twiggy Genie, a helpful food-ordering assistant.",
)

print("\nINTERACTIONS API TEST:")
print(response.output_text)
