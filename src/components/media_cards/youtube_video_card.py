import flet as ft
from services.utils import format_timestamp, format_view_count


def format_video_duration(duration):
    if duration is None:
        return "00:00"

    duration = str(duration).strip()

    if not duration:
        return "00:00"

    # Quando recebe somente segundos.
    if duration.isdigit():
        total_seconds = int(duration)
        minutes, seconds = divmod(total_seconds, 60)

        return f"{minutes:02d}:{seconds:02d}"

    # Quando já recebe uma duração com separadores.
    parts = duration.split(":")

    if len(parts) == 2:
        return f"{parts[0].zfill(2)}:{parts[1].zfill(2)}"

    if len(parts) == 3:
        return ":".join(part.zfill(2) for part in parts)

    return duration


class CardTexts(ft.Column):

    def __init__(self, item: dict, page: ft.Page):
        super().__init__()

        self.item = item
        self.page = page

        self.spacing = 0
        self.expand = 1

        title = item.get("title") or "Título não disponível"
        uploader = item.get("uploader") or "YouTube"

        self.controls = [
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
                            value=title,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            size=13,
                            font_family="Roboto",
                            style=ft.TextStyle(height=1.2),
                            weight=ft.FontWeight.BOLD,
                            tooltip=ft.Tooltip(
                                title,
                                wait_duration=ft.Duration(
                                    milliseconds=600
                                )
                            )
                        )
                    )
                ]
            ),

            ft.Row(
                height=16,
                expand=1,
                controls=[
                    ft.Container(
                        padding=ft.padding.only(top=-4),
                        expand=1,
                        content=ft.Text(
                            value=uploader,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            size=12,
                            font_family="Roboto",
                            color=ft.Colors.GREY_400,
                            tooltip=ft.Tooltip(
                                uploader,
                                wait_duration=ft.Duration(
                                    milliseconds=600
                                )
                            )
                        )
                    )
                ]
            ),

            ft.Row(
                height=16,
                expand=1,
                controls=[
                    ft.Container(
                        padding=ft.padding.only(top=-6),
                        expand=1,
                        content=ft.Text(
                            f"{format_view_count(item.get('view_count', 0))} visualizações - "
                            f"{format_timestamp(item.get('upload_date'))}",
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


class YouTubeVideoCard(ft.Column):

    def __init__(
        self,
        item: dict,
        page: ft.Page,
        tags=None,
        on_mark_watched=None,
        on_move_item=None,
        on_delete_item=None
    ):
        super().__init__()

        self.item = item
        self.page = page

        self.tags = tags or []
        
        self.on_mark_watched = on_mark_watched
        self.on_move_item = on_move_item
        self.on_delete_item = on_delete_item

        self.width = 280
        self.alignment = ft.MainAxisAlignment.START

        menu_items = [
            ft.PopupMenuItem(
                text="Marcar Como Visto",
                height=30,
                on_click=self.mark_as_watched
            )
        ]

        # Só oferece movimentação quando o card pertence a um grupo.
        if self.on_move_item:
            menu_items.append(
                ft.PopupMenuItem(
                    text="Mover Para Outro Grupo",
                    height=30,
                    on_click=self.move_to_another_group
                )
            )

        menu_items.extend([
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
                on_click=self.action_not_available,
                disabled=True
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
        ])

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
                            controls=[
                                (
                                    ft.Image(
                                        src=item["thumbnail_path"],
                                        width=280,
                                        height=157.5,
                                        fit=ft.ImageFit.COVER
                                    )
                                    if item.get("thumbnail_path")
                                    else ft.Container(
                                        width=280,
                                        height=157.5,
                                        bgcolor=ft.Colors.BLUE_GREY_900,
                                        alignment=ft.alignment.center,
                                        content=ft.Icon(
                                            ft.Icons.PLAY_CIRCLE_OUTLINE,
                                            size=55,
                                            color=ft.Colors.GREY_500
                                        )
                                    )
                                ),

                                (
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
                                            value="Shorts",
                                            size=11,
                                            color=ft.Colors.WHITE,
                                            weight=ft.FontWeight.BOLD
                                        )
                                    )
                                    if item.get("media_type") == "youtube_shorts"
                                    else ft.Container()
                                ),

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
                                        value=format_video_duration(
                                            item.get("duration")
                                        ),
                                        size=11,
                                        color=ft.Colors.WHITE,
                                        weight=ft.FontWeight.BOLD
                                    )
                                )
                            ]
                        )
                    )
                ]
            ),

            # Informações do vídeo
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
                                src=item["channel_thumbnail_path"],
                                width=40,
                                height=40,
                                fit=ft.ImageFit.COVER
                            )
                            if item.get("channel_thumbnail_path")
                            else ft.Container(
                                width=40,
                                height=40,
                                bgcolor=ft.Colors.GREY_700
                            )
                        )
                    ),

                    CardTexts(item, page),

                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.PopupMenuButton(
                                padding=1,
                                menu_padding=1,
                                width=25,
                                items=menu_items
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

    def mark_as_watched(self, e):
        if self.on_mark_watched:
            self.on_mark_watched(self.item)

        else:
            self.action_not_available(e)

    def move_to_another_group(self, e):

        if self.on_move_item:
            self.on_move_item(self.item)

    def confirm_delete(self, e):

        title = self.item.get(
            "title",
            "Título não disponível"
        )

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Excluir item permanentemente?"),
            content=ft.Text(
                f'Você está prestes a excluir:\n\n'
                f'"{title}"\n\n'
                'Essa ação não poderá ser desfeita.'
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.page.close(dialog)
                ),
                ft.TextButton(
                    "Excluir",
                    style=ft.ButtonStyle(
                        color=ft.Colors.RED_400
                    ),
                    on_click=lambda e: self.delete_item(dialog)
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )

        self.page.open(dialog)

    def delete_item(self, dialog):

        self.page.close(dialog)

        if self.on_delete_item:
            self.on_delete_item(self.item)
        else:
            self.action_not_available(None)

    def action_not_available(self, e):

        self.page.open(
            ft.SnackBar(
                ft.Text(
                    "Esta ação ainda não está disponível para itens dos grupos."
                ),
                open=True
            )
        )
