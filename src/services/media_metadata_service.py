from dataclasses import asdict

from models.enums.media_type import MediaType

from services.tweet_service import get_tweet_info
from services.generic_metadata_service import get_generic_media_info

from services.db_service import save_media_data


def load_and_save_media_info(item):
    """
    Carrega os metadados de uma mídia usando o extrator adequado
    e salva o resultado na coleção media_data.

    Twitter:
        Usa tweet_service.

    Outros sites:
        Usa generic_metadata_service.

    Retorna:
        dict com os metadados carregados ou None em caso de falha.
    """

    media_type = item.get("media_type")

    if hasattr(media_type, "value"):
        media_type = media_type.value

    try:
        # Twitter
        if media_type == MediaType.TWITTER_TWEET.value:
            media_info = get_tweet_info(item)

        # Outros sites
        else:
            media_info = get_generic_media_info(item)

        if not media_info:
            return None

        # MediaData -> dict
        media_dict = asdict(media_info)

        # Persistência centralizada
        save_media_data(media_dict)

        return media_dict

    except Exception as e:
        print(
            f"Erro ao carregar metadados de "
            f"{item.get('url')}: {e}"
        )

        return None