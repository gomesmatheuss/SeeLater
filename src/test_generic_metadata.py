
from dataclasses import asdict

from services.generic_metadata_service import (
    get_generic_media_info
)


item = {
    "url": "https://www.thingiverse.com/thing:3966776",
    "title": "Thingiverse test"
}

media = get_generic_media_info(item)

if media:

    data = asdict(media)

    for key, value in data.items():
        print(f"{key}: {value}")

else:

    print("Não foi possível obter os metadados.")
