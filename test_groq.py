from groq import Groq, AuthenticationError
from app.config import settings


for index, key in enumerate(settings.groq_api_keys, start=1):

    print(f"\nTesting Groq Key {index}...")

    try:
        client = Groq(
            api_key=key.get_secret_value(),
            max_retries=0,
            timeout=15,
        )

        models = client.models.list()

        print("Status: SUCCESS")
        print(f"Available models: {len(models.data)}")

        if index == 1:
            print("\nModel List:")

            for model in models.data:
                print(model.id)

    except AuthenticationError:
        print("Status: INVALID API KEY")

    except Exception as error:
        print(f"Status: {type(error).__name__}")