
from services.tweet_service import get_tweet_info


tweet = get_tweet_info({
    "url": "https://x.com/chicorinha_/status/2127112043136508141"
})

if tweet:
    print("\nTweet carregado!")
    print("ID:", tweet.id)
    print("Thumbnail:", tweet.thumbnail_path)

    print("\nImagens:")

    for media in tweet.media_files or []:
        print("URL:", media.get("url"))
        print("Arquivo local:", media.get("local_path"))
        print("Alt text:", media.get("altText"))
        print("---")
else:
    print("Falha ao carregar tweet.")
