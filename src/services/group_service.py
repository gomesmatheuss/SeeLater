import os

from services.db_service import (
    get_all_groups,
    get_group_by_id,
    get_group_items,
    get_all_tags,
    get_all_videos,
    get_all_media_data,
    update_group_item,
    move_group_item,
    delete_group_item_with_history,
    update_deleted_item_thumb_status,
    mark_group_item_as_watched_with_history,
    update_watched_item_thumb_status
)

from services.video_service import (
    ensure_video_thumbnail,
    CACHE_DIR
)

from models.enums.load_status import LoadStatus
from models.video import Video


class GroupService:

    def __init__(self):
        self.groups_cache = None
        self.items_cache = {}
        self.videos_cache = None
        self.media_data_cache = None

        self.tags_by_name = {}
        self.tags_loaded = False

        self.checked_video_thumbnails = set()

    # --------------------------------------------------
    # GRUPOS
    # --------------------------------------------------

    def load_groups(self, hard_refresh=False):

        if self.groups_cache is None or hard_refresh:
            self.groups_cache = get_all_groups()

        return self.groups_cache

    def get_groups(self, hard_refresh=False):
        return self.load_groups(hard_refresh)

    def get_group(self, group_id, hard_refresh=False):

        if hard_refresh:
            return get_group_by_id(group_id)

        groups = self.load_groups()

        for group in groups:
            if str(group["_id"]) == str(group_id):
                return group

        group = get_group_by_id(group_id)

        if group:
            self.groups_cache.append(group)

        return group

    # --------------------------------------------------
    # VÍDEOS
    # --------------------------------------------------

    def load_videos(self, hard_refresh=False):
        """
        Carrega os metadados compartilhados dos vídeos.
        """

        if self.videos_cache is None or hard_refresh:
            self.videos_cache = get_all_videos()

        return self.videos_cache

    def load_media_data(self, hard_refresh=False):
        """
        Carrega os metadados compartilhados das outras mídias.
        """

        if self.media_data_cache is None or hard_refresh:
            self.media_data_cache = get_all_media_data()

        return self.media_data_cache

    # --------------------------------------------------
    # ITENS DOS GRUPOS
    # --------------------------------------------------

    
    def get_group_items(self, group_id, hard_refresh=False):
        """
        Retorna os documentos independentes de um grupo,
        combinados com os metadados globais dos vídeos e mídias.

        Os dados próprios do grupo têm prioridade,
        exceto quando o status global é mais atualizado
        que JSON_IMPORTED.
        """

        group_id = str(group_id)

        if group_id not in self.items_cache or hard_refresh:

            group = self.get_group(
                group_id,
                hard_refresh
            )

            if not group:
                return []

            items = get_group_items(group_id)

            videos = self.load_videos(
                hard_refresh=hard_refresh
            )

            media_data = self.load_media_data(
                hard_refresh=hard_refresh
            )

            enriched_items = []

            for item in items:

                media_id = item.get("media_id")

                video_data = videos.get(media_id, {})
                media_info = media_data.get(media_id, {})

                # Se não houver media_id, procura os metadados pela URL.
                if not media_info and item.get("url"):

                    item_url = item.get("url").rstrip("/")

                    for media in media_data.values():

                        if media.get("url", "").rstrip("/") == item_url:
                            media_info = media
                            break

                # Combina os metadados globais com os dados independentes.
                enriched_item = {
                    **media_info,
                    **video_data,
                    **item
                }

                # Aproveita o status global quando o item ainda não
                # possui um resultado de carregamento próprio.
                group_status = item.get("load_status")
                global_status = media_info.get("load_status")

                if (
                    group_status in (None, "json_imported", "ready_for_load")
                    and global_status in ("load_success", "load_failed")
                ):
                    enriched_item["load_status"] = global_status

                # Não exibe itens já marcados como assistidos.
                if enriched_item.get("load_status") == "watched":
                    continue

                # Recupera informações da mídia quando o item do grupo
                # ainda não possui esses dados.
                fields_to_inherit = [
                    "thumbnail_path",
                    "title",
                    "description",
                    "uploader",
                    "uploader_username",
                    "uploader_image_path",
                    "view_count",
                    "like_count",
                    "repost_count",
                    "upload_date",
                    "duration",
                    "channel_id",
                    "channel_thumbnail_path",
                    "media_files"
                ]

                for field in fields_to_inherit:

                    if field in media_info and media_info.get(field):
                        enriched_item[field] = media_info[field]

                    elif not enriched_item.get(field):
                        enriched_item[field] = video_data.get(field)

                enriched_items.append(enriched_item)

            self.items_cache[group_id] = enriched_items

        # Verifica se as thumbnails dos vídeos continuam disponíveis.
        for item in self.items_cache[group_id]:

            if item.get("media_type") not in (
                "youtube_video",
                "youtube_shorts"
            ):
                continue

            media_id = item.get("media_id")

            if not media_id:
                continue

            if media_id in self.checked_video_thumbnails:
                continue

            video_data = self.videos_cache.get(media_id)

            if not video_data:
                continue

            required_fields = [
                "id",
                "url",
                "title",
                "uploader",
                "view_count",
                "thumbnail_path",
                "upload_date",
                "duration",
                "last_update",
                "load_status",
                "media_type",
                "active"
            ]

            if not all(
                field in video_data
                for field in required_fields
            ):
                continue

            video = Video.from_dict(video_data)

            video = ensure_video_thumbnail(video)

            item["thumbnail_path"] = video.thumbnail_path

            self.checked_video_thumbnails.add(media_id)

        return self.items_cache[group_id]

    def get_group_preview(self, group_id, limit=4):
        """
        Retorna os primeiros itens do grupo para sua prévia.
        """

        return self.get_group_items(group_id)[:limit]

    def get_pending_items(self, items):
        """
        Retorna somente os vídeos que ainda aguardam
        o primeiro carregamento de metadados.
        """

        pending_statuses = {
            LoadStatus.JSON_IMPORTED,
            LoadStatus.READY_FOR_LOAD
        }

        pending_items = []

        for item in items:

            # Por enquanto, a fila processa vídeos do YouTube.
            if item.get("media_type") not in (
                "youtube_video",
                "youtube_shorts"
            ):
                continue

            status = item.get(
                "load_status",
                LoadStatus.LOAD_FAILED
            )

            if type(status) == int:
                status = LoadStatus.LOAD_FAILED

            try:

                if not isinstance(status, LoadStatus):
                    status = LoadStatus(status)

            except (ValueError, TypeError):
                continue

            if status in pending_statuses:
                pending_items.append(item)

        return pending_items

    # --------------------------------------------------
    # TAGS
    # --------------------------------------------------

    def load_tags(self, hard_refresh=False):
        """
        Carrega as tags cadastradas e suas cores.
        """

        if not self.tags_loaded or hard_refresh:

            tags = get_all_tags()

            self.tags_by_name = {
                tag["name"]: tag
                for tag in tags
            }

            self.tags_loaded = True

    def get_item_tags(self, item, hard_refresh=False):
        """
        Retorna as tags de um item com suas respectivas cores.
        """

        self.load_tags(hard_refresh)

        if isinstance(item, dict):
            tag_names = item.get("tags", [])
        else:
            tag_names = []

        return [
            {
                "name": tag_name,
                "color": self.tags_by_name.get(
                    tag_name, {}
                ).get("color", "#2196F3")
            }
            for tag_name in tag_names
        ]

    # Compatibilidade temporária com chamadas antigas.
    def get_video_tags(self, item):
        return self.get_item_tags(item)

    # --------------------------------------------------
    # EXCLUSÃO
    # --------------------------------------------------

    def delete_item(self, group_id, item_id):
        """
        Exclui permanentemente um item do grupo,
        registra a exclusão e remove os arquivos locais
        caso não existam outras referências ao conteúdo.
        """

        result = delete_group_item_with_history(
            group_id,
            item_id
        )

        thumbnail_deleted = False
        media_deleted = False

        media_id = result.get("media_id")

        if not result.get("has_other_references"):

            # Diretórios autorizados para limpeza.
            allowed_dirs = [
                os.path.abspath(CACHE_DIR),
                os.path.abspath("./storage/data/tweets")
            ]

            file_paths = []

            thumbnail_path = result.get("thumbnail_path")

            if thumbnail_path:
                file_paths.append(thumbnail_path)

            file_paths.extend(
                result.get("media_paths") or []
            )

            for path in set(file_paths):

                try:
                    file_path = os.path.abspath(path)

                    if not os.path.isfile(file_path):
                        continue

                    allowed = any(
                        os.path.commonpath([directory, file_path]) == directory
                        and file_path != directory
                        for directory in allowed_dirs
                    )

                    if not allowed:
                        continue

                    os.remove(file_path)

                    if path == thumbnail_path:
                        thumbnail_deleted = True
                    else:
                        media_deleted = True

                except (OSError, ValueError):
                    pass

            if thumbnail_deleted:
                update_deleted_item_thumb_status(
                    result["history_id"],
                    True
                )

            if media_id:
                self.checked_video_thumbnails.discard(media_id)

        # Invalida o cache do grupo afetado.
        self.items_cache.pop(str(group_id), None)

        self.groups_cache = None

        result["thumbnail_deleted"] = thumbnail_deleted
        result["media_deleted"] = media_deleted

        return result

    # --------------------------------------------------
    # CACHE
    # --------------------------------------------------

    def invalidate_cache(self):

        self.groups_cache = None
        self.items_cache.clear()
        self.videos_cache = None
        self.media_data_cache = None

        self.tags_by_name.clear()
        self.tags_loaded = False

    
    def mark_item_as_watched(self, group_id, item_id):

        result = mark_group_item_as_watched_with_history(
            group_id,
            item_id
        )

        thumbnail_deleted = False

        if not result["has_other_references"]:
            thumbnail_path = result.get("thumbnail_path")

            if thumbnail_path:
                try:
                    cache_dir = os.path.abspath(CACHE_DIR)
                    file_path = os.path.abspath(thumbnail_path)

                    if (
                        os.path.commonpath([cache_dir, file_path]) == cache_dir
                        and file_path != cache_dir
                        and os.path.isfile(file_path)
                    ):
                        os.remove(file_path)
                        thumbnail_deleted = True

                except (OSError, ValueError):
                    pass

            if thumbnail_deleted:
                update_watched_item_thumb_status(
                    result["history_id"],
                    True
                )

            media_id = result.get("media_id")

            if media_id:
                self.checked_video_thumbnails.discard(media_id)

        self.items_cache.pop(str(group_id), None)

        result["thumbnail_deleted"] = thumbnail_deleted

        return result


    def move_item(self, source_group_id, item_id, destination_group_id):
        """
        Move um item entre grupos e invalida os caches envolvidos.
        """

        move_group_item(
            source_group_id,
            item_id,
            destination_group_id
        )

        # Invalida somente os caches dos grupos envolvidos.
        self.items_cache.pop(str(source_group_id), None)
        self.items_cache.pop(str(destination_group_id), None)

        # Atualiza a lista de grupos na próxima consulta.
        self.groups_cache = None
