
import flet as ft

from services.utils import format_timestamp, format_view_count
from models.enums.load_status import LoadStatus


class TweetCardTexts(ft.Column):

    def __init__(self, item: dict, page: ft.Page):
        super().__init__()

        self.item = item
        self.page = page

        self.spacing = 0
        self.expand = 1

        # tweet_text = item.get("description") or "Descrição não disponível"
        tweet_text = item.get("description") or self.item.get("url") or "Link não disponível"
        author_name = item.get("uploader") or "Usuário do Twitter"
        author_username = item.get("uploader_username") or ""

        if author_username and not author_username.startswith("@"):
            author_username = f"@{author_username}"

        self.controls = [
            # Descrição do tweet
            ft.Row(
                expand=1,
                controls=[
                    ft.Container(
                        padding=ft.padding.only(
                            top=-3,
                            bottom=2
                        ),
                        expand=1,
                        on_click=self.copy_url_to_clipboard,
                        content=ft.Text(
                            value=tweet_text,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            size=13,
                            font_family="Roboto",
                            style=ft.TextStyle(height=1.2),
                            weight=ft.FontWeight.BOLD,
                            tooltip=ft.Tooltip(
                                tweet_text,
                                wait_duration=ft.Duration(
                                    milliseconds=600
                                )
                            )
                        )
                    )
                ]
            ),

            # Nome do autor e username
            ft.Row(
                height=16,
                expand=1,
                controls=[
                    ft.Container(
                        padding=ft.padding.only(top=-4),
                        expand=1,
                        content=ft.Text(
                            value=(
                                f"{author_name} {author_username}"
                                if author_username
                                else author_name
                            ),
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            size=12,
                            font_family="Roboto",
                            color=ft.Colors.GREY_400,
                            tooltip=ft.Tooltip(
                                (
                                    f"{author_name} {author_username}"
                                    if author_username
                                    else author_name
                                ),
                                wait_duration=ft.Duration(
                                    milliseconds=600
                                )
                            )
                        )
                    )
                ]
            ),

            # Curtidas, reposts e data
            ft.Row(
                height=16,
                expand=1,
                controls=[
                    ft.Container(
                        padding=ft.padding.only(top=-6),
                        expand=1,
                        content=ft.Text(
                            self.get_tweet_information(),
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            size=11,
                            font_family="Roboto",
                            color=ft.Colors.GREY_500
                        )
                    )
                ]
            )
        ]

    def get_tweet_information(self):

        information = []

        like_count = self.item.get("like_count")
        repost_count = self.item.get("repost_count")
        tweet_date = self.item.get("upload_date")

        if like_count is not None:
            information.append(
                f"{format_view_count(like_count)} curtidas"
            )

        if repost_count is not None:
            information.append(
                f"{format_view_count(repost_count)} reposts"
            )

        if tweet_date:
            information.append(
                format_timestamp(tweet_date)
            )

        return " - ".join(information) or "Informações indisponíveis"

    def copy_url_to_clipboard(self, e):

        url = self.item.get("url", "")

        if not url:
            return

        self.page.set_clipboard(url)

        self.page.open(
            ft.SnackBar(
                ft.Text(
                    f"Copied to clipboard: {url}"
                ),
                open=True
            )
        )


class TweetCard(ft.Column):

    def __init__(
        self,
        item: dict,
        page: ft.Page,
        tags=None,
        on_delete_item=None,
        on_move_item=None,
        on_load_info=None
    ):
        super().__init__()

        self.item = item
        self.page = page
        self.tags = tags or []
        self.on_delete_item = on_delete_item
        self.on_move_item = on_move_item
        self.on_load_info = on_load_info

        self.width = 280
        self.alignment = ft.MainAxisAlignment.START

        
        # Mídias do tweet.
        media_files = item.get("media_files") or []

        photo_count = sum(
            1 for media in media_files
            if media.get("type") == "photo"
        )

        video_count = sum(
            1 for media in media_files
            if media.get("type") in ("video", "gif", "animated_gif")
        )

        # Texto da quantidade de mídias.
        if photo_count and video_count:
            media_label = f"{photo_count + video_count} itens"

        elif photo_count == 1:
            media_label = "1 foto"

        elif photo_count > 1:
            media_label = f"{photo_count} fotos"

        elif video_count == 1:
            media_label = "1 vídeo"

        elif video_count > 1:
            media_label = f"{video_count} vídeos"

        else:
            media_label = None
     
        load_status = item.get("load_status")

        load_failed_401 = (
            load_status == LoadStatus.LOAD_FAILED_401.value
        )

        load_failed = (
            load_status == LoadStatus.LOAD_FAILED.value
        )

        if load_failed_401:

            thumbnail_content = ft.Container(
                width=280,
                height=157.5,
                bgcolor=ft.Colors.BLUE_GREY_900,
                padding=16,
                alignment=ft.alignment.center,
                content=ft.Column(
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(
                            ft.Icons.LOCK_OUTLINE,
                            size=38,
                            color=ft.Colors.ORANGE_400
                        ),
                        ft.Text(
                            value="Perfil protegido ou acesso restrito",
                            size=13,
                            color=ft.Colors.WHITE,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER
                        ),
                        ft.Text(
                            value="Não foi possível acessar as informações deste tweet.",
                            size=11,
                            color=ft.Colors.GREY_400,
                            text_align=ft.TextAlign.CENTER
                        )
                    ]
                )
            )

        elif load_failed:

            thumbnail_content = ft.Container(
                width=280,
                height=157.5,
                bgcolor=ft.Colors.BLUE_GREY_900,
                padding=16,
                alignment=ft.alignment.center,
                content=ft.Column(
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Icon(
                            ft.Icons.WARNING_AMBER_ROUNDED,
                            size=38,
                            color=ft.Colors.AMBER_400
                        ),
                        ft.Text(
                            value="Falha ao carregar informações",
                            size=13,
                            color=ft.Colors.WHITE,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER
                        ),
                        ft.Text(
                            value="Tente carregar novamente pelo menu do tweet.",
                            size=11,
                            color=ft.Colors.GREY_400,
                            text_align=ft.TextAlign.CENTER
                        )
                    ]
                )
            )

        elif media_files or load_status == LoadStatus.JSON_IMPORTED.value:

            thumbnail_content = (
                ft.Image(
                    src=item["thumbnail_path"],
                    width=280,
                    height=157.5,
                    fit=ft.ImageFit.CONTAIN
                )
                if item.get("thumbnail_path")
                else ft.Container(
                    width=280,
                    height=157.5,
                    bgcolor=ft.Colors.BLUE_GREY_900,
                    alignment=ft.alignment.center,
                    content=ft.Icon(
                        ft.Icons.IMAGE_OUTLINED,
                        size=55,
                        color=ft.Colors.GREY_500
                    )
                )
            )

        else:

            thumbnail_content = ft.Container(
                width=280,
                height=157.5,
                bgcolor=ft.Colors.BLUE_GREY_900,
                padding=16,
                alignment=ft.alignment.center,
                content=ft.Text(
                    value=(
                        item.get("description")
                        or "Tweet sem conteúdo disponível."
                    ),
                    size=14,
                    color=ft.Colors.WHITE,
                    weight=ft.FontWeight.W_500,
                    max_lines=6,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    text_align=ft.TextAlign.CENTER
                )
            )

        thumbnail_controls = [
            thumbnail_content
        ]

        # Quantidade de mídias - canto inferior direito.
        if media_label:
            thumbnail_controls.append(
                ft.Container(
                    right=6,
                    bottom=6,
                    bgcolor=ft.Colors.BLACK,
                    opacity=0.85,
                    padding=ft.padding.symmetric(
                        horizontal=6,
                        vertical=3
                    ),
                    border_radius=ft.border_radius.all(4),
                    content=ft.Text(
                        value=media_label,
                        size=11,
                        color=ft.Colors.WHITE,
                        weight=ft.FontWeight.BOLD
                    )
                )
            )

        # Identificação do tipo de conteúdo - canto inferior esquerdo.
        thumbnail_controls.append(
            ft.Container(
                left=6,
                bottom=6,
                bgcolor=ft.Colors.BLACK,
                opacity=0.85,
                padding=ft.padding.symmetric(
                    horizontal=6,
                    vertical=3
                ),
                border_radius=ft.border_radius.all(4),
                content=ft.Text(
                    value="Tweet",
                    size=11,
                    color=ft.Colors.WHITE,
                    weight=ft.FontWeight.BOLD
                )
            )
        )

        image_count = len(media_files)

        # Quantidade de fotos: aparece somente quando houver mais de uma.
        if image_count > 1:
            thumbnail_controls.append(
                ft.Container(
                    right=6,
                    bottom=6,
                    bgcolor=ft.Colors.BLACK,
                    opacity=0.85,
                    padding=ft.padding.symmetric(
                        horizontal=6,
                        vertical=3
                    ),
                    border_radius=ft.border_radius.all(4),
                    content=ft.Text(
                        value=f"{image_count} fotos",
                        size=11,
                        color=ft.Colors.WHITE,
                        weight=ft.FontWeight.BOLD
                    )
                )
            )

        self.controls = [
            # Thumbnail
            ft.Row(
                [
                    ft.Container(
                        width=280,
                        height=157.5,
                        border_radius=ft.border_radius.all(8),
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        content=ft.Stack(
                            controls=thumbnail_controls
                        )
                    )
                ]
            ),

            # Informações do tweet
            ft.Row(
                [
                    ft.Container(
                        width=40,
                        height=40,
                        border_radius=20,
                        margin=ft.margin.only(top=2),
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        content=(
                            ft.Image(
                                src=item["uploader_image_path"],
                                width=40,
                                height=40,
                                fit=ft.ImageFit.COVER
                            )
                            if item.get("uploader_image_path")
                            else ft.Container(
                                width=40,
                                height=40,
                                bgcolor=ft.Colors.GREY_700,
                                alignment=ft.alignment.center,
                                content=ft.Icon(
                                    ft.Icons.PERSON,
                                    color=ft.Colors.GREY_400
                                )
                            )
                        )
                    ),

                    TweetCardTexts(item, page),

                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.PopupMenuButton(
                                padding=1,
                                menu_padding=1,
                                width=25,
                                items=[
                                    ft.PopupMenuItem(
                                        text="Marcar Como Visto",
                                        height=30,
                                        on_click=self.action_not_available,
                                        disabled=True
                                    ),

                                    *(
                                        [
                                            ft.PopupMenuItem(
                                                text="Mover Para Outro Grupo",
                                                height=30,
                                                on_click=self.move_to_another_group
                                            )
                                        ]
                                        if self.on_move_item
                                        else []
                                    ),

                                    ft.PopupMenuItem(
                                        text="Mover Para o Topo",
                                        height=30,
                                        on_click=self.action_not_available,
                                        disabled=True
                                    ),

                                    ft.PopupMenuItem(
                                        text="Mover Para Último",
                                        height=30,
                                        on_click=self.action_not_available,
                                        disabled=True
                                    ),

                                    ft.PopupMenuItem(
                                        text="Carregar Informações",
                                        height=30,
                                        on_click=self.load_info
                                    ),

                                    ft.PopupMenuItem(
                                        text="Ocultar",
                                        height=30,
                                        on_click=self.action_not_available,
                                        disabled=True
                                    ),

                                    ft.PopupMenuItem(
                                        text="Excluir",
                                        height=30,
                                        on_click=self.confirm_delete
                                    )
                                ]
                            )
                        ]
                    )
                ],
                vertical_alignment=ft.CrossAxisAlignment.START
            )
        ]

        # Faixa de tags: somente aparece quando existem tags.
        if self.tags:
            self.controls.append(
                self.create_tags_bar()
            )

    def create_tags_bar(self):

        self.tags_list = ft.ListView(
            horizontal=True,
            spacing=5,
            padding=0,
            height=22,
            auto_scroll=False,
            controls=[
                ft.Container(
                    height=18,
                    margin=0,
                    padding=ft.padding.symmetric(
                        horizontal=9,
                        vertical=0
                    ),
                    alignment=ft.alignment.center,
                    bgcolor=ft.Colors.TRANSPARENT,
                    border=ft.border.all(1, tag["color"]),
                    border_radius=5,
                    content=ft.Text(
                        value=tag["name"],
                        size=10,
                        color=tag["color"],
                        weight=ft.FontWeight.BOLD,
                        max_lines=1,
                        no_wrap=True,
                        style=ft.TextStyle(height=1.0)
                    )
                )
                for tag in self.tags
            ]
        )

        return ft.Row(
            height=24,
            spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.IconButton(
                    icon=ft.Icons.CHEVRON_LEFT,
                    icon_size=19,
                    width=22,
                    height=24,
                    padding=0,
                    on_click=self.scroll_tags_left
                ),

                ft.Container(
                    expand=True,
                    height=22,
                    padding=0,
                    content=self.tags_list
                ),

                ft.IconButton(
                    icon=ft.Icons.CHEVRON_RIGHT,
                    icon_size=19,
                    width=22,
                    height=24,
                    padding=0,
                    on_click=self.scroll_tags_right
                )
            ]
        )

    def scroll_tags_left(self, e):
        self.tags_list.scroll_to(
            delta=-160,
            duration=200
        )

    def scroll_tags_right(self, e):
        self.tags_list.scroll_to(
            delta=160,
            duration=200
        )

    def confirm_delete(self, e):
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Excluir tweet permanentemente?"),
            content=ft.Text(
                self.item.get("description")
                or self.item.get("title")
                or "Tweet sem descrição"
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.page.close(dialog),
                ),
                ft.TextButton(
                    "Excluir",
                    on_click=lambda e: self.delete_item(dialog),
                ),
            ],
        )

        self.page.open(dialog)


    def delete_item(self, dialog):
        self.page.close(dialog)

        if self.on_delete_item:
            self.on_delete_item(self.item)
        else:
            self.action_not_available(None)

    def load_info(self, e):

        if self.on_load_info:
            self.on_load_info(self.item)
        else:
            self.action_not_available(None)

    def move_to_another_group(self, e):

        if self.on_move_item:
            self.on_move_item(self.item)

    def action_not_available(self, e):

        self.page.open(
            ft.SnackBar(
                ft.Text(
                    "Esta ação ainda não está disponível para itens dos grupos."
                ),
                open=True
            )
        )
