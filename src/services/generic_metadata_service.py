
import os
import re
import hashlib
import mimetypes
import requests

from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import urlparse
from lxml import etree

from models.media_data import MediaData


# ==================================
# CONFIGURAÇÕES
# ==================================

MEDIA_CACHE_DIR = "./storage/data/media"
THUMBNAIL_DIR = os.path.join(
    MEDIA_CACHE_DIR,
    "thumbnails"
)

os.makedirs(THUMBNAIL_DIR, exist_ok=True)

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

def get_media_id(url, media_type):

    if "thingiverse.com" in url.lower():

        match = re.search(
            r"/thing:(\d+)",
            url
        )

        if match:
            return f"thingiverse_{match.group(1)}"

    url_hash = hashlib.sha1(
        url.encode("utf-8")
    ).hexdigest()[:16]

    return f"{media_type}_{url_hash}"


def get_media_type(url):

    hostname = urlparse(url).hostname or ""
    hostname = hostname.lower()

    if hostname.endswith("thingiverse.com"):
        return "website"

    return "website"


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
        or (soup.title.string.strip() if soup.title and soup.title.string else None)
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
        # print(">>>", str(result)[:500])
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

    # Autor
    uploader = get_xpath_text(
        '//a[contains(@class, "DetailPageTitle__thingTitleLink")]'
    )

    # print(">>>", uploader)

    # Data de publicação
    upload_date = get_xpath_text(
        '//a[contains(@class, "DetailPageTitle__thingTitleLink")]/following-sibling::div/text()'
    )

    upload_date = parse_date(upload_date)

    # Imagens adicionais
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

def download_image(url, media_id):

    if not url:
        return None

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
            THUMBNAIL_DIR,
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

    # ==================================
    # THINGIVERSE
    # ==================================

    hostname = (
        urlparse(url).hostname or ""
    ).lower()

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
