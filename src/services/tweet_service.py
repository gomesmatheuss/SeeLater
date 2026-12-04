import os
import json
import re
import pathlib
import shutil
import urllib.request
import urllib.error

from dataclasses import asdict
from datetime import datetime
from models.media_data import MediaData
from services.db_service import save_media_data


TWEET_CACHE_DIR = "./storage/data/tweets"
TWEET_THUMBNAIL_DIR = os.path.join(TWEET_CACHE_DIR, "thumbnails")
TWEET_MEDIA_DIR = os.path.join(TWEET_CACHE_DIR, "media")

FXTWITTER_API = "https://api.fxtwitter.com/2/status/{}"


for directory in [TWEET_THUMBNAIL_DIR, TWEET_MEDIA_DIR]:
    pathlib.Path(directory).mkdir(parents=True, exist_ok=True)


def get_tweet_thumbnail_path(tweet_id):
    if not tweet_id:
        return None

    return os.path.join(
        TWEET_THUMBNAIL_DIR,
        f"{tweet_id}.jpg"
    )


def get_tweet_media_path(tweet_id, image_index):
    if not tweet_id:
        return None

    tweet_media_dir = os.path.join(
        TWEET_MEDIA_DIR,
        str(tweet_id)
    )

    pathlib.Path(tweet_media_dir).mkdir(
        parents=True,
        exist_ok=True
    )

    return os.path.join(
        tweet_media_dir,
        f"{image_index}.jpg"
    )


def download_tweet_image(url, destination):
    """
    Baixa uma imagem e salva localmente.
    Retorna o caminho do arquivo ou None em caso de erro.
    """

    if not url:
        return None

    # Evita baixar novamente uma imagem já armazenada.
    if os.path.isfile(destination):
        return destination

    try:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "SeeLater/1.0"
            }
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            content_type = response.headers.get(
                "Content-Type",
                ""
            ).lower()

            if not content_type.startswith("image/"):
                print(
                    f"Conteúdo não é uma imagem: {content_type}"
                )
                return None

            image_data = response.read()

        if not image_data:
            return None

        # Grava primeiro em arquivo temporário para evitar
        # deixar arquivos incompletos em caso de falha.
        temp_path = destination + ".tmp"

        with open(temp_path, "wb") as file:
            file.write(image_data)

        os.replace(temp_path, destination)

        return destination

    except Exception as error:
        print(f"Erro ao baixar imagem do tweet: {error}")

        try:
            if os.path.exists(destination + ".tmp"):
                os.remove(destination + ".tmp")
        except OSError:
            pass

        return None


def download_tweet_media(tweet_id, media_files):
    """
    Baixa as imagens do tweet e atualiza os caminhos locais.

    Cada item de media_files recebe o campo local_path.
    A primeira imagem baixada também é usada como thumbnail.
    """

    updated_media = []
    thumbnail_path = None

    for index, media in enumerate(media_files):
        media_data = media.copy()

        # Por enquanto, baixamos somente imagens estáticas.
        if media_data.get("type") != "photo":
            media_data["local_path"] = None
            updated_media.append(media_data)
            continue

        image_url = media_data.get("url")
        destination = get_tweet_media_path(tweet_id, index)

        local_path = download_tweet_image(
            image_url,
            destination
        )

        media_data["local_path"] = local_path

        if local_path and thumbnail_path is None:
            thumbnail_path = get_tweet_thumbnail_path(tweet_id)

            # A thumbnail é uma cópia da primeira imagem.
            if not os.path.isfile(thumbnail_path):
                shutil.copy2(
                    local_path,
                    thumbnail_path
                )

        updated_media.append(media_data)

    return updated_media, thumbnail_path


def get_tweet_info(tab):
    url = tab.get("url")

    if not url:
        return None

    match = re.search(
        r"(?:x\.com|twitter\.com)/[^/]+/status/(\d+)",
        url
    )

    if not match:
        print("URL de tweet inválida.")
        return None

    original_id = match.group(1)

    request = urllib.request.Request(
        FXTWITTER_API.format(original_id),
        headers={
            "User-Agent": "SeeLater/1.0"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        if result.get("code") != 200:
            print("FxTwitter não retornou uma publicação válida.")
            return None

        data = result.get("status") or {}
        author = data.get("author") or {}
        media = data.get("media") or {}

        tweet_date = data.get("created_at")

        if tweet_date:
            tweet_date = datetime.strptime(
                tweet_date,
                "%a %b %d %H:%M:%S %z %Y"
            ).replace(tzinfo=None)

        media_files = media.get("all") or []

        # Baixa as imagens e obtém a thumbnail.
        media_files, thumbnail_path = download_tweet_media(
            original_id,
            media_files
        )

        return MediaData(
            id=f"twitter_{original_id}",
            url=data.get("url") or url,
            media_type="twitter_tweet",

            description=data.get("text"),
            thumbnail_path=thumbnail_path,

            uploader=author.get("name"),
            uploader_username=author.get("screen_name"),
            uploader_image_path=author.get("avatar_url"),

            view_count=data.get("views"),
            like_count=data.get("likes"),
            repost_count=data.get("reposts"),

            upload_date=tweet_date,
            last_update=datetime.now(),

            media_files=media_files
        )

    except urllib.error.HTTPError as error:
        print(f"Erro HTTP FxTwitter: {error.code}")
        return None

    except urllib.error.URLError as error:
        print(f"Erro de conexão FxTwitter: {error}")
        return None

    except Exception as error:
        print(f"Erro ao carregar tweet: {error}")
        return None

def load_and_save_tweet_info(item):
    """
    Carrega as informações de um tweet pelo FxTwitter
    e salva o resultado na coleção media_data.

    Retorna os dados atualizados ou None em caso de falha.
    """

    url = item.get("url")

    if not url:
        print("Não foi possível carregar o tweet: URL não encontrada.")
        return None

    try:
        # Reaproveita a função existente de consulta ao FxTwitter.
        media = get_tweet_info({
            "url": url
        })

        if media is None:
            return None

        # Converte MediaData para dicionário.
        media_dict = asdict(media)

        # Salva ou atualiza o registro no MongoDB.
        save_media_data(media_dict)

        print(
            f"Informações do tweet carregadas: {media_dict['id']}"
        )

        return media_dict

    except Exception as e:
        print(f"Erro ao carregar informações do tweet: {e}")
        return None
