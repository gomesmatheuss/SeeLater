
import os
import re
import hashlib
import mimetypes
import requests

from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import urlparse
from lxml import etree
from PIL import Image

from models.media_data import MediaData
from models.enums.media_type import MediaType


# ==================================
# CONFIGURAÇÕES
# ==================================

MEDIA_CACHE_DIR = "./storage/data/media"

THUMBNAIL_DIR = os.path.join(
    MEDIA_CACHE_DIR,
    "thumbnails"
)

# Diretórios especiais para imagens do Twitter
TWITTER_MEDIA_DIR = "./storage/data/tweets/media"
TWITTER_THUMBNAIL_DIR = "./storage/data/tweets/thumbnails"

os.makedirs(THUMBNAIL_DIR, exist_ok=True)
os.makedirs(TWITTER_MEDIA_DIR, exist_ok=True)
os.makedirs(TWITTER_THUMBNAIL_DIR, exist_ok=True)

REQUEST_TIMEOUT = 30

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


# ==================================
# IDENTIFICAÇÃO
# ==================================

def is_twitter_media_url(url):

    parsed = urlparse(url)

    hostname = (parsed.hostname or "").lower()

    return (
        hostname == "pbs.twimg.com"
        and parsed.path.lower().startswith("/media/")
    )


def get_media_id(url, media_type):

    if "thingiverse.com" in url.lower():

        match = re.search(
            r"/thing:(\d+)",
            url
        )

        if match:
            return f"thingiverse_{match.group(1)}"

    if is_twitter_media_url(url):

        url_hash = hashlib.sha1(
            url.encode("utf-8")
        ).hexdigest()[:16]

        return f"twitter_image_{url_hash}"

    url_hash = hashlib.sha1(
        url.encode("utf-8")
    ).hexdigest()[:16]

    return f"{media_type}_{url_hash}"


def get_media_type(url):

    if is_twitter_media_url(url):
        return MediaType.IMAGE.value

    hostname = (
        urlparse(url).hostname or ""
    ).lower()

    if hostname.endswith("thingiverse.com"):
        return MediaType.WEBSITE.value

    return MediaType.WEBSITE.value


# ==================================
# REQUISIÇÃO HTTP
# ==================================

def get_page_html(url):

    try:

        response = requests.get(
            url,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        return response.text

    except requests.RequestException as error:

        print(
            f"Erro ao acessar página {url}: {error}"
        )

        return None


# ==================================
# EXTRAÇÃO DE METADADOS GENÉRICOS
# ==================================

def get_meta_content(soup, *attributes):

    for attribute in attributes:

        tag = soup.find(
            "meta",
            attrs=attribute
        )

        if tag and tag.get("content"):
            return tag["content"].strip()

    return None


def get_generic_page_info(soup):

    title = (
        get_meta_content(
            soup,
            {"property": "og:title"},
            {"name": "twitter:title"}
        )
        or (
            soup.title.get_text(strip=True)
            if soup.title
            else None
        )
    )

    description = get_meta_content(
        soup,
        {"property": "og:description"},
        {"name": "description"},
        {"name": "twitter:description"}
    )

    thumbnail = get_meta_content(
        soup,
        {"property": "og:image"},
        {"name": "twitter:image"}
    )

    uploader = get_meta_content(
        soup,
        {"property": "article:author"},
        {"name": "author"}
    )

    upload_date = get_meta_content(
        soup,
        {"property": "article:published_time"},
        {"name": "date"}
    )

    return {
        "title": title,
        "description": description,
        "thumbnail": thumbnail,
        "uploader": uploader,
        "upload_date": parse_date(upload_date)
    }


# ==================================
# THINGIVERSE
# ==================================

def get_thingiverse_info(soup):

    html = etree.HTML(str(soup))

    def get_xpath_text(xpath):

        result = html.xpath(xpath)

        if not result:
            return None

        if isinstance(result[0], str):
            return result[0].strip()

        return result[0].text_content().strip()

    title = get_meta_content(
        soup,
        {"property": "og:title"}
    )

    description = get_meta_content(
        soup,
        {"property": "og:description"}
    )

    thumbnail = get_meta_content(
        soup,
        {"property": "og:image"}
    )

    uploader = get_xpath_text(
        '//a[contains(@class, "DetailPageTitle__thingTitleLink")]'
    )

    upload_date = get_xpath_text(
        '//a[contains(@class, "DetailPageTitle__thingTitleLink")]/following-sibling::div/text()'
    )

    upload_date = parse_date(upload_date)

    media_files = []

    image_divs = html.xpath(
        '//div[contains(@class, "CarouselThumbnails__carouselThumbnailsWrapper")]/div'
    )

    for div in image_divs:

        images = div.xpath(".//img")

        for img in images:

            image_url = (
                img.get("src")
                or img.get("data-src")
                or img.get("srcset")
            )

            if image_url:

                media_files.append({
                    "url": image_url,
                    "alt": img.get("alt")
                })

    return {
        "title": title,
        "description": description,
        "thumbnail": thumbnail,
        "uploader": uploader,
        "uploader_username": None,
        "upload_date": upload_date,
        "media_files": media_files
    }


# ==================================
# DOWNLOAD DE IMAGENS
# ==================================

def download_image(
    url,
    media_id,
    destination_dir=None
):

    if not url:
        return None

    if destination_dir is None:
        destination_dir = THUMBNAIL_DIR

    os.makedirs(
        destination_dir,
        exist_ok=True
    )

    try:

        response = requests.get(
            url,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
            stream=True
        )

        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type",
            ""
        ).split(";")[0].lower()

        if not content_type.startswith("image/"):
            return None

        extension = mimetypes.guess_extension(
            content_type
        ) or ".jpg"

        destination = os.path.join(
            destination_dir,
            f"{media_id}{extension}"
        )

        if os.path.isfile(destination):
            return destination

        temp_path = destination + ".tmp"

        with open(temp_path, "wb") as file:

            for chunk in response.iter_content(8192):

                if chunk:
                    file.write(chunk)

        os.replace(
            temp_path,
            destination
        )

        return destination

    except requests.RequestException as error:

        print(
            f"Erro ao baixar imagem: {error}"
        )

        return None

    except OSError as error:

        print(
            f"Erro ao salvar imagem: {error}"
        )

        return None


# ==================================
# CRIAÇÃO DE THUMBNAIL
# ==================================

def create_thumbnail(
    original_path,
    media_id
):

    if not original_path:
        return None

    os.makedirs(
        TWITTER_THUMBNAIL_DIR,
        exist_ok=True
    )

    thumbnail_path = os.path.join(
        TWITTER_THUMBNAIL_DIR,
        f"{media_id}.jpg"
    )

    if os.path.isfile(thumbnail_path):
        return thumbnail_path

    try:

        with Image.open(original_path) as image:

            image.thumbnail(
                (640, 360),
                Image.Resampling.LANCZOS
            )

            if image.mode != "RGB":
                image = image.convert("RGB")

            image.save(
                thumbnail_path,
                "JPEG",
                quality=85,
                optimize=True
            )

        return thumbnail_path

    except Exception as error:

        print(
            f"Erro ao criar thumbnail: {error}"
        )

        return None


# ==================================
# TWITTER - IMAGEM DIRETA
# ==================================

def get_twitter_image_info(item):

    url = item.get("url")

    media_id = (
        item.get("media_id")
        or item.get("content_id")
        or get_media_id(
            url,
            MediaType.IMAGE.value
        )
    )

    # Baixa a imagem original
    original_path = download_image(
        url,
        media_id,
        TWITTER_MEDIA_DIR
    )

    if not original_path:
        return None

    # Cria uma cópia reduzida para o card
    thumbnail_path = create_thumbnail(
        original_path,
        media_id
    )

    # O título vem do importador, que já capturou
    # o título da aba/página de origem.
    title = (
        item.get("title")
        or "Imagem do Twitter"
    )

    return MediaData(
        id=media_id,
        url=url,
        media_type=MediaType.IMAGE.value,
        title=title,
        description=None,
        thumbnail_path=thumbnail_path or original_path,
        uploader=None,
        uploader_username=None,
        upload_date=None,
        last_update=datetime.now(),
        media_files=[
            {
                "url": url,
                "path": original_path
            }
        ],
        active=True
    )


# ==================================
# UTILITÁRIOS
# ==================================

def parse_date(value):

    if not value:
        return None

    try:

        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).replace(tzinfo=None)

    except (ValueError, TypeError):
        return None


# ==================================
# SERVIÇO PRINCIPAL
# ==================================

def get_generic_media_info(item):

    url = item.get("url")

    if not url:
        return None

    media_type = get_media_type(url)

    # ==================================
    # TWITTER - IMAGEM DIRETA
    # ==================================

    if is_twitter_media_url(url):

        return get_twitter_image_info(item)

    # ==================================
    # IDENTIFICAÇÃO
    # ==================================

    media_id = (
        item.get("media_id")
        or item.get("content_id")
        or get_media_id(url, media_type)
    )

    html = get_page_html(url)

    if not html:
        return None

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    hostname = (
        urlparse(url).hostname or ""
    ).lower()

    # ==================================
    # THINGIVERSE
    # ==================================

    if hostname.endswith("thingiverse.com"):

        metadata = get_thingiverse_info(soup)

    # ==================================
    # OUTROS SITES
    # ==================================

    else:

        metadata = get_generic_page_info(soup)

        metadata["uploader_username"] = None
        metadata["media_files"] = []

    # ==================================
    # THUMBNAIL LOCAL
    # ==================================

    thumbnail_path = download_image(
        metadata.get("thumbnail"),
        media_id
    )

    # ==================================
    # RESULTADO
    # ==================================

    return MediaData(
        id=media_id,
        url=url,
        media_type=media_type,

        title=(
            metadata.get("title")
            or item.get("title")
            or "Título não disponível"
        ),

        description=metadata.get("description"),

        thumbnail_path=thumbnail_path,

        uploader=metadata.get("uploader"),
        uploader_username=metadata.get("uploader_username"),

        upload_date=metadata.get("upload_date"),

        last_update=datetime.now(),

        media_files=metadata.get("media_files", []),

        active=True
    )
