import os
import cloudinary
import cloudinary.uploader
from django.core.files.storage import Storage

class CloudinaryDirectStorage(Storage):
    def __init__(self):
        cloudinary.config(
            cloud_name=os.environ.get('CLOUDINARY_CLOUD_NAME'),
            api_key=os.environ.get('CLOUDINARY_API_KEY'),
            api_secret=os.environ.get('CLOUDINARY_API_SECRET'),
            secure=True
        )

    def _save(self, name, content):
        res = cloudinary.uploader.upload(
            content,
            folder="segurospro",
            resource_type="auto"
        )
        return res['secure_url']

    def url(self, name):
        return name

    def exists(self, name):
        return False
