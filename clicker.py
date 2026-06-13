import os
import time
from dataclasses import dataclass
from pathlib import Path
from subprocess import check_output
import numpy as np

from solver import HexIndex


def xdotool(*args: str) -> str:
    res = check_output(['xdotool'] + list(args))
    return res.decode().strip()


box_size = np.array([1366, 768])
zero = np.array([610, 350])
x_offset = np.array([66, 0])
y_offset = np.array([331, -574]) / 10.0
new_game = np.array([595, 731])

class Clicker:
    om_win: str = ''
    box_origin: np.ndarray

    def xdotool_safe(self, *args: str):
        current_focus = xdotool('getwindowfocus')
        if self.om_win != current_focus:
            raise Exception("OM lost focus, emergency stop!")
        return xdotool(*args)

    def move_in_box(self, pos: np.ndarray):
        pos_in_box = self.box_origin + pos

        self.xdotool_safe('mousemove', '--sync', '--window', self.om_win, str(int(pos_in_box[0])), str(int(pos_in_box[1])))

    def move_fixed(self, pos: np.ndarray):
        self.move_in_box(pos + np.array([1, 1]))
        self.move_in_box(pos)

    def click(self):
        self.xdotool_safe('click', '--window', self.om_win, '1')

    def init_win(self):
        self.om_win = xdotool('search', 'Opus Magnum')
        print('OM win id:', self.om_win)

        xdotool('windowactivate', '--sync', self.om_win)

        g_str = self.xdotool_safe('getwindowgeometry', self.om_win)
        win_geom = np.array(list(map(int, g_str.splitlines()[2].strip().removeprefix('Geometry:').strip().split('x'))))
        # print(win_geom)
        self.box_origin = (win_geom - box_size) / 2

    def click_atom(self, pos: HexIndex):
        coords = zero + x_offset*pos.x + y_offset*pos.y
        print(x_offset*pos.x, y_offset*pos.y, zero, coords)
        self.move_fixed(coords)
        self.click()

    def new_game(self):
        try:
            os.unlink('/tmp/solitaire_dump.txt')
        except Exception as _:
            ...

        self.move_fixed(new_game)
        self.click()
        while not Path("/tmp/solitaire_dump.txt").exists():
            time.sleep(0.1)
        print('New game started')







if __name__ == '__main__':
    clicker = Clicker()
    clicker.init_win()
    # time.sleep(0.5)
    # clicker.move_in_box(zero+np.array([1, 0]))
    # clicker.move_in_box(zero)
    # clicker.click()
    clicker.new_game()