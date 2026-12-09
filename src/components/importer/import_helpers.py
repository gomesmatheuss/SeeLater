
from urllib.parse import urlparse, parse_qs
from models.enums.media_type import MediaType


MEDIA_TYPES = [
    (media_type.value, media_type.value.replace("_", " ").title())
    for media_type in MediaType
]


def detect_media_type(url):
    try:
        parsed = urlparse(url)
        hostname = parsed.netloc.lower().split(":")[0]
        path = parsed.path.lower()

        # Imagens hospedadas diretamente no Twitter/X
        if hostname == "pbs.twimg.com" and path.startswith("/media/"):
            return MediaType.IMAGE.value

        youtube_domains = {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "music.youtube.com",
            "youtu.be"
        }

        twitter_domains = {
            "x.com",
            "www.x.com",
            "twitter.com",
            "www.twitter.com"
        }

        if hostname in twitter_domains:
            if "/status/" in path:
                return MediaType.TWITTER_TWEET.value

        if hostname in youtube_domains:
            if path.startswith("/shorts/"):
                return MediaType.YOUTUBE_SHORTS.value

            if hostname == "youtu.be":
                return MediaType.YOUTUBE_VIDEO.value

            if path.startswith("/watch"):
                return MediaType.YOUTUBE_VIDEO.value

            if (
                path.startswith("/@")
                or path.startswith("/channel/")
                or path.startswith("/c/")
                or path.startswith("/user/")
            ):
                return MediaType.YOUTUBE_CHANNEL.value

        return MediaType.WEBSITE.value

    except Exception:
        return MediaType.WEBSITE.value


def extract_media_id(url, media_type):
    if media_type == MediaType.TWITTER_TWEET.value:
        try:
            parsed = urlparse(url)
            hostname = parsed.netloc.lower().split(":")[0]

            if hostname not in {
                "x.com",
                "www.x.com",
                "twitter.com",
                "www.twitter.com"
            }:
                return None

            import re

            match = re.search(
                r"/status/(\d+)",
                parsed.path
            )

            if match:
                return f"twitter_{match.group(1)}"

        except Exception:
            pass

        return None

    if media_type == MediaType.IMAGE.value:
        try:
            parsed = urlparse(url)

            if parsed.netloc.lower().split(":")[0] == "pbs.twimg.com":
                import hashlib

                image_hash = hashlib.sha1(
                    url.encode("utf-8")
                ).hexdigest()[:16]

                return f"twitter_image_{image_hash}"

        except Exception:
            pass

        return None

    if media_type == MediaType.WEBSITE.value:
        try:
            parsed = urlparse(url)

            hostname = parsed.netloc.lower().split(":")[0]

            if hostname in {
                "thingiverse.com",
                "www.thingiverse.com"
            }:
                import re

                match = re.search(
                    r"/thing:(\d+)",
                    parsed.path
                )

                if match:
                    return f"thingiverse_{match.group(1)}"

        except Exception:
            pass

        return None

    if media_type not in (
        MediaType.YOUTUBE_VIDEO.value,
        MediaType.YOUTUBE_SHORTS.value
    ):
        return None

    try:
        parsed = urlparse(url)
        hostname = parsed.netloc.lower().split(":")[0]

        if hostname == "youtu.be":
            return parsed.path.strip("/").split("/")[0] or None

        query = parse_qs(parsed.query)

        if query.get("v"):
            return query["v"][0]

        path_parts = [
            part for part in parsed.path.split("/")
            if part
        ]

        if len(path_parts) >= 2 and path_parts[0] == "shorts":
            return path_parts[1]

    except Exception:
        pass

    return None
