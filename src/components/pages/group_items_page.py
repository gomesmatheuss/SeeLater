import flet as ft
import threading

from components.media_card_assembler import MediaCardAssembler
from components.media_collection import MediaCollection
from components.search_bar import SearchBar

from services.group_service import GroupService
from services.db_service import update_group_item
from services.video_queue_service import get_video_queue
from services.media_metadata_service import load_and_save_media_info
from services.tweet_service import load_and_save_tweet_info

from components.importer.import_dialog import ImportItemsDialog


class GroupItemsPage(ft.Column):

    def __init__(self, page: ft.Page, group: dict, on_back=None):
        super().__init__()

        self.page = page
        self.app_page = page
        self.group = group
        self.on_back = on_back

        self.service = GroupService()
        self.video_queue = get_video_queue()
        self.loading_media = set()

        self.search_term = ""
        self.items_per_page = 54
        self.all_items = []

        self.expand = True
        self.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        self.spacing = 5

        # ==================================
        # HEADER
        # ==================================

        description = group.get("description", "")

        self.description_text = ft.Text(
            description,
            size=12,
            color=ft.Colors.GREY_400,
            # visible=bool(description)
            visible=False
        )

        self.description_button = ft.IconButton(
            icon=ft.Icons.VISIBILITY,
            icon_size=18,
            tooltip="Mostrar descrição",
            visible=bool(description),
            on_click=self.toggle_description
        )

        self.header = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    tooltip="Voltar para grupos",
                    on_click=self.go_back
                ),
                ft.Column(
                    spacing=2,
                    expand=True,
                    controls=[
                        ft.Row(
                            spacing=5,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(
                                    group.get("name", "Grupo"),
                                    size=20,
                                    weight=ft.FontWeight.BOLD
                                ),
                                ft.Container(expand=True),
                                self.description_button
                            ]
                        ),
                        self.description_text
                    ]
                )
            ]
        )

        # ==================================
        # BARRA DE PESQUISA
        # ==================================

        self.search_bar = SearchBar(
            on_search=self.on_search,
            on_add=self.open_import_dialog
        )

        self.search_container = ft.Container(
            content=self.search_bar,
            padding=ft.padding.symmetric(horizontal=15)
        )

        # ==================================
        # COLEÇÃO
        # ==================================

        self.collection = MediaCollection(
            on_page_change=self.on_page_change,
            card_builder=self.create_card,
            items_per_page=self.items_per_page,
            empty_message="Nenhum item encontrado neste grupo."
        )

        self.controls = [
            self.header,
            self.search_container,
            self.collection
        ]

        self.load_items()

    # ==================================
    # NAVEGAÇÃO
    # ==================================

    def go_back(self, e):
        if self.on_back:
            self.on_back()

    def toggle_description(self, e):
        self.description_text.visible = not self.description_text.visible

        if self.description_text.visible:
            self.description_button.icon = ft.Icons.VISIBILITY_OFF
            self.description_button.tooltip = "Ocultar descrição"
        else:
            self.description_button.icon = ft.Icons.VISIBILITY
            self.description_button.tooltip = "Mostrar descrição"

        self.page.update()

    # ==================================
    # CARDS
    # ==================================

    def create_card(self, item):

        return MediaCardAssembler.create_card(
            item=item,
            page=self.page,
            tags=self.service.get_item_tags(item),
            on_mark_watched=self.confirm_mark_as_watched,
            on_move_item=self.open_move_item_dialog,
            on_delete_item=self.delete_item,
            on_load_info=self.load_media_info
        )

    # ==================================
    # CARREGAMENTO DE INFORMAÇÕES DA MÍDIA
    # ==================================

    def load_media_info(self, item):

        media_id = item.get("media_id") or item.get("url")

        if not media_id:
            return

        # Evita carregar a mesma mídia simultaneamente.
        if media_id in self.loading_media:
            return

        self.loading_media.add(media_id)

        self.page.open(
            ft.SnackBar(
                content=ft.Text(
                    "Carregando informações da mídia..."
                ),
                open=True
            )
        )

        thread = threading.Thread(
            target=self.load_media_info_worker,
            args=(item, media_id),
            daemon=True
        )

        thread.start()

    def load_media_info_worker(self, item, media_id):

        media_type = item.get("media_type")

        # Tweets utilizam o serviço específico do Twitter.
        if media_type == "twitter_tweet":
            result = load_and_save_tweet_info(item)

        else:
            result = load_and_save_media_info(item)

        success = result is not None

        if success:

            new_media_id = result.get("id")

            if not new_media_id:
                success = False

            elif not item.get("media_id"):

                try:
                    update_group_item(
                        item["group_id"],
                        item["_id"],
                        {"media_id": new_media_id}
                    )

                    item["media_id"] = new_media_id

                except Exception as e:

                    success = False

                    print(
                        f"Erro ao atualizar media_id do item: {e}"
                    )

        try:

            self.app_page.run_task(
                self.refresh_after_media_load,
                media_id,
                success
            )

        except Exception as e:

            self.loading_media.discard(media_id)

            print(
                f"Erro ao agendar atualização da mídia: {e}"
            )

    async def refresh_after_media_load(self, media_id, success):

        self.loading_media.discard(media_id)

        if self.page is None:
            return

        # Atualiza os dados e limpa o cache do grupo.
        self.load_items(hard_refresh=True)

        if success:

            message = "Informações da mídia atualizadas."

        else:

            message = "Não foi possível carregar as informações da mídia."

        self.page.open(
            ft.SnackBar(
                content=ft.Text(message),
                open=True
            )
        )

    # ==================================
    # CARREGAMENTO DOS ITENS
    # ==================================

    def load_items(self, hard_refresh=False):

        self.all_items = self.service.get_group_items(
            group_id=str(self.group["_id"]),
            hard_refresh=hard_refresh
        )

        self.update_cards()

    def get_filtered_items(self):

        search_term = self.search_term.lower().strip()

        if not search_term:
            return self.all_items

        filtered_items = []

        for item in self.all_items:

            tags = self.service.get_item_tags(item)

            tag_names = [
                tag["name"].lower()
                for tag in tags
            ]

            title = item.get("title", "").lower()
            url = item.get("url", "").lower()

            if (
                search_term in title
                or search_term in url
                or any(search_term in tag for tag in tag_names)
            ):
                filtered_items.append(item)

        return filtered_items

    # ==================================
    # FILA DE CARREGAMENTO
    # ==================================

    def enqueue_pending_items(self, items):

        pending_items = self.service.get_pending_items(items)

        for item in pending_items:
            try:
                self.video_queue.enqueue(
                    item,
                    on_complete=self.on_video_load_complete
                )
            except ValueError as e:
                print(
                    f"Item ignorado na fila: "
                    f"{item.get('title') or 'Sem título'} | "
                    f"URL: {item.get('url')} | "
                    f"Motivo: {e}"
                )

    def on_video_load_complete(self, video_id, video, error):

        if error:
            return

        if self.page is None:
            return

        try:
            self.app_page.run_task(
                self.refresh_after_video_load
            )

        except Exception as e:
            print(f"Erro ao atualizar grupo após carregamento: {e}")

    async def refresh_after_video_load(self):

        if self.page is None:
            return

        self.load_items(hard_refresh=True)

    # ==================================
    # BUSCA E PAGINAÇÃO
    # ==================================

    def on_search(self, query):

        self.search_term = query or ""
        self.collection.pagination.current_page = 0

        self.update_cards()

    def on_page_change(self, page):
        self.update_cards()

    # ==================================
    # ATUALIZAÇÃO DA COLEÇÃO
    # ==================================

    def update_cards(self):

        filtered_items = self.get_filtered_items()

        current_page = self.collection.pagination.current_page

        start = current_page * self.items_per_page
        end = start + self.items_per_page

        page_items = filtered_items[start:end]

        # Atualiza a coleção.
        self.collection.set_items(
            items=page_items,
            total_items=len(filtered_items),
            current_page=current_page
        )

        # Atualiza o contador da barra de pesquisa.
        if page_items:
            count_start = start + 1
            count_end = start + len(page_items)
        else:
            count_start = 0
            count_end = 0

        self.search_bar.set_count(
            count_start,
            count_end,
            len(filtered_items)
        )

        self.enqueue_pending_items(page_items)

        self.page.update()

    # ==================================
    # IMPORTAÇÃO
    # ==================================

    def open_import_dialog(self, e):

        existing_items = self.service.get_group_items(
            group_id=str(self.group["_id"])
        )

        dialog = ImportItemsDialog(
            group=self.group,
            existing_items=existing_items,
            on_import_complete=lambda: self.load_items(hard_refresh=True)
        )

        self.page.open(dialog)

    # ==================================
    # MARCADO COMO VISTO
    # ==================================

    def confirm_mark_as_watched(self, item):

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Marcar como visto"),
            content=ft.Text(
                "Deseja realmente marcar este item como visto?"
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.page.close(dialog)
                ),
                ft.TextButton(
                    "Confirmar",
                    on_click=lambda e: self.mark_item_as_watched(
                        item,
                        dialog
                    )
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )

        self.page.open(dialog)

    def mark_item_as_watched(self, item, dialog):

        self.page.close(dialog)

        try:
            self.service.mark_item_as_watched(
                group_id=str(self.group["_id"]),
                item_id=str(item["_id"])
            )

            self.load_items(hard_refresh=True)

        except Exception as e:

            print(f"Erro ao marcar item como visto: {e}")

            self.page.open(
                ft.SnackBar(
                    content=ft.Text(
                        "Não foi possível marcar o item como visto."
                    ),
                    open=True
                )
            )

    # ==================================
    # EXCLUIR ITEM
    # ==================================

    def delete_item(self, item):

        try:

            result = self.service.delete_item(
                group_id=str(self.group["_id"]),
                item_id=str(item["_id"])
            )

            self.load_items(hard_refresh=True)

            if result.get("thumbnail_deleted"):
                message = "Item excluído e thumbnail removida do cache."
            else:
                message = "Item excluído permanentemente."

            self.page.open(
                ft.SnackBar(
                    content=ft.Text(message),
                    open=True
                )
            )

        except Exception as e:

            print(f"Erro ao excluir item do grupo: {e}")

            self.page.open(
                ft.SnackBar(
                    content=ft.Text(
                        "Não foi possível excluir o item."
                    ),
                    open=True
                )
            )

    # ==================================
    # MOVER ITEM DE GRUPO
    # ==================================

    def open_move_item_dialog(self, item):

        groups = self.service.get_groups(hard_refresh=True)

        # Remove o grupo atual da lista de destinos.
        available_groups = [
            group
            for group in groups
            if str(group["_id"]) != str(self.group["_id"])
        ]

        if not available_groups:
            self.page.open(
                ft.SnackBar(
                    content=ft.Text(
                        "Não existem outros grupos disponíveis."
                    ),
                    open=True
                )
            )
            return

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Mover para outro grupo"),
            content=ft.Container(
                width=350,
                height=300,
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        ft.TextButton(
                            text=group.get("name", "Grupo"),
                            on_click=lambda e, g=group:
                                self.move_item_to_group(item, g, dialog)
                        )
                        for group in available_groups
                    ]
                )
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.page.close(dialog)
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )

        self.page.open(dialog)

    def move_item_to_group(self, item, destination_group, dialog):

        self.page.close(dialog)

        try:

            self.service.move_item(
                source_group_id=str(self.group["_id"]),
                item_id=str(item["_id"]),
                destination_group_id=str(destination_group["_id"])
            )

            self.load_items(hard_refresh=True)

            self.page.open(
                ft.SnackBar(
                    content=ft.Text(
                        f'Item movido para "{destination_group["name"]}".'
                    ),
                    open=True
                )
            )

        except Exception as e:

            print(f"Erro ao mover item entre grupos: {e}")

            self.page.open(
                ft.SnackBar(
                    content=ft.Text(str(e)),
                    open=True
                )
            )
