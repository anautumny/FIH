"""Rarity catch cues must be distinct, audible data and protected from other SFX."""
import hashlib
import os
import unittest
from unittest.mock import patch

os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
from fih.audio.manager import AudioManager


class CatchAudioTests(unittest.TestCase):
    def setUp(self):
        self.audio = AudioManager()

    def tearDown(self):
        self.audio.stop()
        pygame.mixer.quit()

    def test_all_seven_rarities_have_distinct_non_silent_cues(self):
        signatures = set()
        for rarity, key in self.audio.CATCH_SOUNDS.items():
            with self.subTest(rarity=rarity):
                channel = self.audio.catch(rarity)
                sound = self.audio.sound(key)
                self.assertTrue(channel.get_busy())
                self.assertIs(channel.get_sound(), sound)
                self.assertGreater(sound.get_volume(), 0)
                self.assertGreater(sound.get_length(), .2)
                self.assertTrue(any(sound.get_raw()))
                signatures.add(hashlib.sha256(sound.get_raw()).digest())
                self.audio.play_sfx("confirm")
                self.assertIs(channel.get_sound(), sound)
        self.assertEqual(len(signatures), 7)

    def test_full_ordinary_channels_cannot_drop_catch_or_interrupt_ambience(self):
        self.audio.play_ambience("ocean_waves")
        ambient = self.audio.ambient_channel.get_sound()
        for index in range(2, pygame.mixer.get_num_channels()):
            pygame.mixer.Channel(index).play(self.audio.sound("cast"), loops=-1)
        self.assertIsNone(self.audio.play_sfx("confirm"))
        channel = self.audio.catch("rare")
        self.assertIs(channel.get_sound(), self.audio.sound(self.audio.CATCH_SOUNDS['rare']))
        self.assertIs(self.audio.ambient_channel.get_sound(), ambient)

    def test_music_restores_after_cue_and_respects_mute_without_restarting(self):
        self.audio.play_music("balaring_harbor")
        base = self.audio.tracks["balaring_harbor"]["volume"] * self.audio.levels['music']
        with patch("pygame.mixer.music.load", side_effect=AssertionError("Music restarted")):
            self.audio.catch("epic")
            self.assertAlmostEqual(pygame.mixer.music.get_volume(), base * .3, delta=.02)
            self.audio.set_volume(.5)
            self.assertAlmostEqual(pygame.mixer.music.get_volume(), base * .5 * .3, delta=.02)
            self.audio.catch_channel.stop()
            self.audio.update()
            self.assertFalse(self.audio.catch_ducking)
            self.assertAlmostEqual(pygame.mixer.music.get_volume(), base * .5, delta=.02)
            self.audio.set_volume(0)
            self.audio.catch("legendary")
            self.audio.catch_channel.stop()
            self.audio.update()
            self.assertEqual(pygame.mixer.music.get_volume(), 0)


if __name__ == "__main__": unittest.main()
