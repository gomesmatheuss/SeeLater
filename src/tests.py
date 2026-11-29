
import json
import re
import urllib.request
import urllib.error


API_URL = "https://api.fxtwitter.com/2/status/{}"


def main():

    url = input("URL do tweet: ").strip()

    match = re.search(
        r"(?:x\.com|twitter\.com)/[^/]+/status/(\d+)",
        url
    )

    if not match:
        print("URL de tweet inválida.")
        return

    tweet_id = match.group(1)

    api_url = API_URL.format(tweet_id)

    request = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": "SeeLater/1.0"
        }
    )

    print("\nConsultando FxTwitter API...\n")

    try:

        with urllib.request.urlopen(
            request,
            timeout=30
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        print("Resposta recebida!\n")

        print("=" * 60)
        print("JSON COMPLETO")
        print("=" * 60)

        print(
            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            )
        )

        print("\n" + "=" * 60)
        print("RESUMO")
        print("=" * 60)

        print("Código:", result.get("code"))

        status = result.get("status") or {}
        author = status.get("author") or {}
        media = status.get("media") or {}

        print("ID:", status.get("id"))
        print("Texto:", status.get("text"))
        print("Autor:", author.get("name"))
        print("Username:", author.get("screen_name"))
        print("Curtidas:", status.get("likes"))
        print("Reposts:", status.get("reposts"))
        print("Data:", status.get("created_at"))

        photos = media.get("photos") or []
        videos = media.get("videos") or []

        print("Quantidade de fotos:", len(photos))
        print("Quantidade de vídeos:", len(videos))

    except urllib.error.HTTPError as error:

        print("Erro HTTP:", error.code)
        print(error.read().decode("utf-8", errors="replace"))

    except Exception as error:

        print("Erro:", error)


if __name__ == "__main__":
    main()
