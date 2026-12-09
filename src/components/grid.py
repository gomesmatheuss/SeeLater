import flet as ft
import threading

from dataclasses import asdict

from components.media_collection import MediaCollection
from components.media_card_assembler import MediaCardAssembler

from services.grid_service import GridService
from services.video_queue_service import get_video_queue
from services.tweet_service import load_and_save_tweet_info


class Grid(ft.Column):

    def __init__(self, page: ft.Page, on_count_change=None):
        super().__init__()

        # Referência permanente à página principal.
        self.app_page = page
        self.on_count_change = on_count_change

        self.search_term = ""
        self.items_per_page = 54

        self.service = GridService()

        # Instância compartilhada da fila.
        self.video_queue = get_video_queue()

        self.expand = True
        self.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        self.scroll = ft.ScrollMode.HIDDEN

        self.collection = MediaCollection(
            on_page_change=self.on_page_change,
            card_builder=self.create_card,
            items_per_page=self.items_per_page,
            empty_message="Nenhum vídeo encontrado."
        )

        self.controls = [
            self.collection
        ]

        self.update_cards()

    # ==================================
    # CRIAÇÃO DOS CARDS
    # ==================================

    def create_card(self, video):

        return MediaCardAssembler.create_card(
            item=video,
            page=self.app_page,
            tags=self.service.get_video_tags(video),
            on_mark_watched=self.confirm_mark_as_watched,
            on_delete_item=self.delete_home_item,
            on_load_info=self.load_tweet_info
        )

    # ==================================
    # ATUALIZAÇÃO DOS CARDS
    # ==================================

    def on_page_change(self, page):
        self.update_cards(
            change_page=True
        )

    def update_cards(
        self,
        search_term="",
        change_page=False,
        hard_refresh=False
    ):

        if not change_page:
            self.search_term = search_term
            self.collection.pagination.current_page = 0

        current_page = self.collection.pagination.current_page

        videos = self.service.get_page_videos(
            current_page=current_page,
            items_per_page=self.items_per_page,
            search_term=self.search_term,
            hard_refresh=hard_refresh
        )

        total_items = self.service.get_total_items(
            self.search_term
        )

        # Atualiza o intervalo exibido na barra de pesquisa.
        if total_items > 0 and videos:
            start = current_page * self.items_per_page + 1
            end = start + len(videos) - 1
        else:
            start = 0
            end = 0

        if self.on_count_change:
            self.on_count_change(
                start,
                end,
                total_items
            )

        self.collection.set_items(
            items=videos,
            total_items=total_items,
            current_page=current_page
        )

        # Solicita o carregamento dos vídeos pendentes.
        self.enqueue_pending_videos(videos)

        self.app_page.update()

    # ==================================
    # FILA DE CARREGAMENTO
    # ==================================

    def enqueue_pending_videos(self, videos):

        pending_tabs = self.service.get_pending_tabs(
            videos
        )

        for tab in pending_tabs:

            try:
                self.video_queue.enqueue(
                    tab,
                    on_complete=self.on_video_load_complete
                )

            except Exception as e:

                print(
                    f"Erro ao adicionar vídeo à fila: {e}"
                )

    def on_video_load_complete(
        self,
        video_id,
        video,
        error
    ):

        # Em caso de falha, não atualiza a página
        # automaticamente, evitando novas tentativas
        # consecutivas sem intervenção.
        if error is not None:
            return

        try:
            self.app_page.run_task(
                self.refresh_after_video_load
            )

        except Exception as e:

            print(
                "Erro ao agendar atualização da Home:",
                e
            )

    async def refresh_after_video_load(self):

        self.update_cards(
            change_page=True,
            hard_refresh=True
        )

    # ==================================
    # MARCADO COMO VISTO
    # ==================================

    def confirm_mark_as_watched(self, video):

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Marcar como visto"),
            content=ft.Text(
                "Deseja realmente marcar este vídeo como visto?"
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.app_page.close(dialog)
                ),
                ft.TextButton(
                    "Confirmar",
                    on_click=lambda e: self.mark_video_as_watched(
                        video,
                        dialog
                    )
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )

        self.app_page.open(dialog)


    def mark_video_as_watched(self, video, dialog):

        self.app_page.close(dialog)

        try:

            self.service.mark_as_watched(video)

            self.update_cards(
                hard_refresh=True
            )

        except Exception as e:

            print(f"Erro ao marcar vídeo como visto: {e}")

            self.app_page.open(
                ft.SnackBar(
                    ft.Text(
                        "Não foi possível marcar o vídeo como visto."
                    ),
                    open=True
                )
            )

    # ==================================
    # CARREGAMENTO DE INFORMAÇÕES DO TWEET
    # ==================================

    def load_tweet_info(self, item):

        if not isinstance(item, dict):
            item = asdict(item)

        thread = threading.Thread(
            target=self.load_tweet_info_worker,
            args=(item,),
            daemon=True
        )

        thread.start()

        self.app_page.open(
            ft.SnackBar(
                ft.Text("Carregando informações do tweet..."),
                open=True
            )
        )


    def load_tweet_info_worker(self, item):

        result = load_and_save_tweet_info(item)

        try:
            self.app_page.run_task(
                self.refresh_after_tweet_load,
                result is not None
            )

        except Exception as e:
            print(f"Erro ao agendar atualização do tweet: {e}")


    async def refresh_after_tweet_load(self, success):

        if success:
            self.update_cards(
                change_page=True,
                hard_refresh=True
            )

            self.app_page.open(
                ft.SnackBar(
                    ft.Text("Informações do tweet atualizadas."),
                    open=True
                )
            )

        else:
            self.app_page.open(
                ft.SnackBar(
                    ft.Text("Não foi possível carregar as informações do tweet."),
                    open=True
                )
            )

    # ==================================
    # EXCLUSÃO DE TWEETS DA HOME
    # ==================================

    def delete_home_item(self, item):

        try:

            self.service.delete_home_item(item)

            self.update_cards(
                hard_refresh=True
            )

            self.app_page.open(
                ft.SnackBar(
                    ft.Text("Tweet excluído da Home."),
                    open=True
                )
            )

        except Exception as e:

            print(
                f"Erro ao excluir tweet da Home: {e}"
            )

            self.app_page.open(
                ft.SnackBar(
                    ft.Text(
                        "Não foi possível excluir o tweet."
                    ),
                    open=True
                )
            )
