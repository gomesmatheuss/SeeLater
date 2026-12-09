from components.media_cards.youtube_video_card import YouTubeVideoCard
from components.media_cards.tweet_card import TweetCard
from components.media_cards.generic_media_card import GenericMediaCard


class MediaCardAssembler:

    @staticmethod
    def create_card(
        item,
        page,
        tags=None,
        on_mark_watched=None,
        on_move_item=None,
        on_delete_item=None,
        on_load_info=None
    ):

        if isinstance(item, dict):
            item_data = item.copy()
        else:
            item_data = item.__dict__.copy()

        media_type = item_data.get("media_type", "website")

        # Converte enums para seus valores em string.
        media_type = getattr(media_type, "value", media_type)

        # Mantém o formato padronizado para os cards.
        item_data["media_type"] = media_type

        card_types = {
            "youtube_video": YouTubeVideoCard,
            "youtube_shorts": YouTubeVideoCard,
            "twitter_tweet": TweetCard,
        }

        card_class = card_types.get(media_type, GenericMediaCard)

        if card_class == YouTubeVideoCard:
            return card_class(
                item=item_data,
                page=page,
                tags=tags,
                on_mark_watched=on_mark_watched,
                on_move_item=on_move_item,
                on_delete_item=on_delete_item
            )

        if card_class == TweetCard:
            return card_class(
                item=item_data,
                page=page,
                tags=tags,
                on_delete_item=on_delete_item,
                on_move_item=on_move_item,
                on_load_info=on_load_info
            )

        return card_class(
            item=item_data,
            page=page,
            tags=tags,
            on_move_item=on_move_item,
            on_delete_item=on_delete_item,
            on_load_info=on_load_info
        )
    