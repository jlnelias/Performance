import os

from mistralai.client import Mistral


def main() -> None:
    api_key = os.environ["MISTRAL_API_KEY"]
    client = Mistral(api_key=api_key)

    response = client.chat.complete(
        model="mistral-small-latest",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Quel est le meilleur fromage français ?"},
        ],
    )

    print(response.choices[0].message.content)


if __name__ == "__main__":
    main()
