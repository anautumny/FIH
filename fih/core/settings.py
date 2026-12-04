"""Atomic player preferences, separate from adventures and their schema."""
import json
import math
import os
from pathlib import Path
import tempfile

from fih.audio.manager import AudioManager


class DisplaySettings:
    def __init__(self, path):
        self.path = Path(path)
        self.fullscreen = False
        self.boss_animations = True
        self.boss_notifications = True
        self.error = ''
        try:
            document = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(document, dict) or type(document.get('fullscreen')) is not bool:
                raise ValueError('Invalid display settings')
            for key in ('boss_animations', 'boss_notifications'):
                if type(document.get(key, True)) is not bool:
                    raise ValueError('Invalid capture setting')
            self.fullscreen = document['fullscreen']
            self.boss_animations = document.get('boss_animations', True)
            self.boss_notifications = document.get('boss_notifications', True)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, RecursionError):
            self.error = 'Could not load display settings; using windowed mode.'

    def save(self, fullscreen):
        temporary = None
        self.fullscreen = fullscreen
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.path.parent,
                                             prefix='display-', suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                json.dump({'fullscreen': fullscreen, 'boss_animations': self.boss_animations,
                           'boss_notifications': self.boss_notifications}, stream)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            self.error = ''
            return True
        except OSError:
            self.error = 'Could not save display preference.'
            return False
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass


class SoundSettings:
    def __init__(self, path):
        self.path = Path(path)
        self.values = {'master': 1.0, **AudioManager.DEFAULT_LEVELS}
        self.error = ''
        try:
            document = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(document, dict): raise ValueError('Invalid sound settings')
            for key in self.values:
                value = document.get(key, self.values[key])
                if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
                    raise ValueError('Invalid sound level')
            self.values.update({key: document[key] for key in self.values if key in document})
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, OverflowError, RecursionError):
            self.error = 'Could not load sound settings; using soft defaults.'

    def save(self, audio):
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            values = {'master': audio.master_volume, **audio.levels}
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.path.parent,
                                             prefix='sound-', suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(values, stream, indent=2, allow_nan=False)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            self.values, self.error = values, ''
            return True
        except (OSError, ValueError, TypeError, OverflowError, RecursionError):
            self.error = 'Could not save sound settings.'
            return False
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
