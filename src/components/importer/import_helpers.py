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
                return "twitter_tweet"

        if hostname in youtube_domains:
            if path.startswith("/shorts/"):
                return "youtube_shorts"

            if hostname == "youtu.be":
                return "youtube_video"

            if path.startswith("/watch"):
                return "youtube_video"

            if (
                path.startswith("/@")
                or path.startswith("/channel/")
                or path.startswith("/c/")
                or path.startswith("/user/")
            ):
                return "youtube_channel"

        return "website"

    except Exception:
        return "website"


def extract_media_id(url, media_type):
    if media_type == "twitter_tweet":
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

    if media_type == "website":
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

    if media_type not in ("youtube_video", "youtube_shorts"):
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
