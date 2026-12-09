from dataclasses import dataclass
from datetime import datetime
from models.enums.load_status import LoadStatus


@dataclass
class MediaData:
    id: str
    url: str
    media_type: str

    title: str = None
    description: str = None
    thumbnail_path: str = None

    uploader: str = None
    uploader_username: str = None
    uploader_image_path: str = None

    view_count: int = None
    like_count: int = None
    repost_count: int = None

    upload_date: datetime = None
    load_status: str = LoadStatus.LOAD_SUCCESS.value
    last_update: datetime = None

    media_files: list = None
    active: bool = True
