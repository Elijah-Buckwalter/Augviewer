from PIL import Image
import augment_image
import dataset
from viewer import Viewer

class ImageViewer(Viewer):
    TITLE = "Images"
    AUGS, CHANNEL_KEYS, EXTENSIONS = augment_image.AUGS, augment_image.CHANNEL_KEYS, dataset.EXTENSIONS
    load = staticmethod(dataset.load)

    def augment(self, img, args):
        return augment_image.apply(img, *args, channels=self.channels())

    def picture(self, img, result, width):
        return result.resize((width, width), Image.Resampling.BILINEAR)
