"""Frozen save paths and the actual icon container used by the Windows build."""
from io import BytesIO
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT','1')
import pygame
from fih.core.config import Config,ROOT,default_save_path


class ExecutablePackagingTests(unittest.TestCase):
    def test_source_saves_keep_the_existing_location(self):
        with patch('sys.frozen',False,create=True):
            self.assertEqual(Config().save_path,ROOT/'saves/progress.json')

    def test_frozen_saves_stay_outside_the_extracted_assets(self):
        with tempfile.TemporaryDirectory() as folder,patch('sys.frozen',True,create=True),patch.dict(os.environ,{'LOCALAPPDATA':folder}):
            expected=Path(folder)/'FIH/saves/progress.json'
            self.assertEqual(Config().save_path,expected)
            self.assertNotEqual(Config().root,expected.parent)
            self.assertEqual(Config(save_path=Path(folder)/'custom.json').save_path,Path(folder)/'custom.json')

    def test_frozen_path_has_a_home_fallback(self):
        with patch('sys.frozen',True,create=True),patch.dict(os.environ,{'LOCALAPPDATA':''}):
            self.assertEqual(default_save_path(),Path.home()/'AppData/Local/FIH/saves/progress.json')

    def test_windows_icon_has_all_seven_sizes_and_real_transparency(self):
        raw=(ROOT/'assets/app/fih.ico').read_bytes()
        self.assertEqual(struct.unpack_from('<HHH',raw),(0,1,7))
        for index,size in enumerate((16,24,32,48,64,128,256)):
            w,h,_,_,planes,bits,length,offset=struct.unpack_from('<BBBBHHII',raw,6+index*16)
            self.assertEqual((w or 256,h or 256,planes,bits),(size,size,1,32))
            image=pygame.image.load(BytesIO(raw[offset:offset+length]),'icon.png')
            self.assertEqual(image.get_size(),(size,size))
            alpha=pygame.image.tobytes(image,'RGBA')[3::4]
            self.assertIn(0,alpha);self.assertIn(255,alpha)


if __name__=='__main__':unittest.main()
