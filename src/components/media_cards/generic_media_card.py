import flet as ft
from models.enums.media_type import MediaType


class GenericMediaCard(ft.Column):

    def __init__(
        self,
        item: dict,
        page: ft.Page,
        tags=None,
        on_load_info=None,
        on_move_item=None,
        on_delete_item=None
    ):
        super().__init__()

        self.item = item
        self.page = page
        self.tags = tags or []
        self.on_load_info = on_load_info
        self.on_move_item = on_move_item
        self.on_delete_item = on_delete_item

        self.width = 280
        self.alignment = ft.MainAxisAlignment.START

        title = item.get("title") or "Título não disponível"
        url = item.get("url") or ""

        # ==================================
        # MENU DE AÇÕES
        # ==================================

        menu_items = [
            ft.PopupMenuItem(
                text="Marcar Como Visto",
                height=30,
                on_click=self.action_not_available,
                disabled=True
            )
        ]

        # Mover para outro grupo só fica disponível
        # quando a página fornece o callback.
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
                on_click=self.load_info,
                disabled=self.on_load_info is None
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

        # ==================================
        # CONTEÚDO DO CARD
        # ==================================

        self.controls = [
            # Imagem ou placeholder
            ft.Row(
                [
                    ft.Container(
                        width=280,
                        height=157.5,
                        border_radius=ft.border_radius.all(8),
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        content=(
                            ft.Image(
                                src=item["thumbnail_path"],
                                width=280,
                                height=157.5,
                                fit=(
                                    ft.ImageFit.CONTAIN
                                    if item.get("media_type") == MediaType.IMAGE.value
                                    else ft.ImageFit.COVER
                                )
                            )
                            if item.get("thumbnail_path")
                            else ft.Container(
                                width=280,
                                height=157.5,
                                bgcolor=ft.Colors.BLUE_GREY_900,
                                alignment=ft.alignment.center,
                                content=ft.Icon(
                                    ft.Icons.LINK,
                                    size=55,
                                    color=ft.Colors.GREY_500
                                )
                            )
                        )
                    )
                ]
            ),

            # Informações do conteúdo
            ft.Row(
                [
                    ft.Column(
                        spacing=0,
                        expand=1,
                        controls=[

                            # Título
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

                            # URL
                            ft.Row(
                                height=16,
                                expand=1,
                                controls=[
                                    ft.Container(
                                        padding=ft.padding.only(top=-4),
                                        expand=1,
                                        content=ft.Text(
                                            value=url,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            size=12,
                                            font_family="Roboto",
                                            color=ft.Colors.GREY_400,
                                            tooltip=ft.Tooltip(
                                                url,
                                                wait_duration=ft.Duration(
                                                    milliseconds=600
                                                )
                                            )
                                        )
                                    )
                                ]
                            ),

                            # Espaço equivalente à terceira linha do YouTube
                            ft.Row(
                                height=16,
                                expand=1,
                                controls=[
                                    ft.Container(
                                        padding=ft.padding.only(top=-6),
                                        expand=1,
                                        content=ft.Text(
                                            "",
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
                    ),

                    # Menu de ações do item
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

        if self.tags:
            self.controls.append(
                self.create_tags_bar()
            )

    # ==================================
    # COPIAR URL
    # ==================================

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

    # ==================================
    # BARRA DE TAGS
    # ==================================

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

    # ==================================
    # CARREGAR INFORMAÇÕES
    # ==================================

    def load_info(self, e):

        if self.on_load_info:
            self.on_load_info(self.item)

    # ==================================
    # MOVER PARA OUTRO GRUPO
    # ==================================

    def move_to_another_group(self, e):

        if self.on_move_item:
            self.on_move_item(self.item)

    # ==================================
    # EXCLUIR ITEM
    # ==================================

    def confirm_delete(self, e):

        title = self.item.get("title") or "este item"

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Excluir Item"),
            content=ft.Text(
                f'Deseja realmente excluir "{title}"? '
                "Esta ação não poderá ser desfeita."
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.page.close(dialog)
                ),

                ft.TextButton(
                    "Excluir",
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

    # ==================================
    # AÇÃO NÃO DISPONÍVEL
    # ==================================

    def action_not_available(self, e):

        self.page.open(
            ft.SnackBar(
                ft.Text(
                    "Esta ação ainda não está disponível para itens dos grupos."
                ),
                open=True
            )
        )