import sys
from enum import Enum
from dataclasses import dataclass, field
import re


class Atom(Enum):
    SALT = 1
    AIR = 2
    EARTH = 3
    FIRE = 4
    WATER = 5
    QUICKSILVER = 6
    GOLD = 7
    SILVER = 8
    COPPER = 9
    IRON = 10
    TIN = 11
    LEAD = 12
    VITAE = 13
    MORS = 14

    def __str__(self):
        return self.name


metals = {Atom.GOLD, Atom.SILVER, Atom.COPPER, Atom.IRON, Atom.TIN, Atom.LEAD}
regulars = {Atom.AIR, Atom.EARTH, Atom.FIRE, Atom.WATER}


@dataclass(frozen=True, eq=True)
class HexIndex:
    x: int
    y: int

    def __add__(self, other: HexIndex):
        return HexIndex(self.x + other.x, self.y + other.y)

    def __repr__(self):
        return f'({self.x:2}, {self.y:2})'


adjacent_offsets = [
    HexIndex(1, 0),
    HexIndex(0, 1),
    HexIndex(-1, 1),
    HexIndex(-1, 0),
    HexIndex(0, -1),
    HexIndex(1, -1),
]


@dataclass()
class GameState:
    board: dict[HexIndex, Atom]

    current_metal: Atom = Atom.LEAD
    atom_counts: dict[Atom, int] = field(init=False)
    available_atoms: dict[Atom, set[HexIndex]] = field(init=False)

    def __post_init__(self):
        self.atom_counts = {a: 0 for a in Atom}
        self.available_atoms = {a: set() for a in Atom}

        for pos, atom in self.board.items():
            self.atom_counts[atom] += 1
            if self.is_available(pos):
                self.available_atoms[atom].add(pos)

    def is_available(self, pos: HexIndex) -> bool:
        max_free = 0
        cur_free = 0

        for _ in range(2):
            for offset in adjacent_offsets:
                if (pos + offset) not in self.board:
                    cur_free += 1
                else:
                    max_free = max(max_free, cur_free)
                    cur_free = 0
        max_free = max(max_free, cur_free)
        return max_free >= 3

    def pop_atom(self, pos: HexIndex) -> Atom:
        res = self.board.pop(pos)
        self.atom_counts[res] -= 1
        self.available_atoms[res].remove(pos)
        if res == self.current_metal:
            self.current_metal = Atom(res.value - 1)
        self._update_availability_around(pos)
        # print(f'Pop:  {pos}{res}')
        return res

    def put_atom(self, pos: HexIndex, atom: Atom):
        # print(f'Push:  {pos}{atom}')
        self.board[pos] = atom
        self.atom_counts[atom] += 1
        if self.is_available(pos):
            self.available_atoms[atom].add(pos)
        if atom in metals:
            self.current_metal = atom
        self._update_availability_around(pos)

    def _update_availability_around(self, pos: HexIndex):
        for offset in adjacent_offsets:
            self._update_availability(pos + offset)

    def _update_availability(self, pos: HexIndex):
        if pos not in self.board:
            return
        atom = self.board[pos]
        available = self.is_available(pos)
        if available:
            self.available_atoms[atom].add(pos)
        elif pos in self.available_atoms[atom]:
            self.available_atoms[atom].remove(pos)

    def get_moves(self) -> list[tuple[HexIndex, ...]]:
        res: list[tuple[HexIndex, ...]] = []

        # gold
        if self.current_metal == Atom.GOLD and len(gs := self.available_atoms[Atom.GOLD]) > 0:
            res.append((next(iter(gs)),))

        # regular elements with themselves
        for a in regulars:
            atoms = list(self.available_atoms[a])
            if len(atoms) < 2:
                continue
            for i in range(len(atoms)):
                for j in range(i + 1, len(atoms)):
                    res.append((atoms[i], atoms[j]))

        # mors with vitae
        for m_pos in self.available_atoms[Atom.MORS]:
            for v_pos in self.available_atoms[Atom.VITAE]:
                res.append((m_pos, v_pos))

        # metal with quicksilver
        if self.current_metal != Atom.GOLD and len(ms := self.available_atoms[self.current_metal]) > 0 and len(
                qs := self.available_atoms[Atom.QUICKSILVER]) > 0:
            m_pos = next(iter(ms))
            for q_pos in qs:
                res.append((m_pos, q_pos))

        # regular elements with salt
        sc = self.atom_counts[Atom.SALT]
        reserved_salt = sum([self.atom_counts[a2] % 2 for a2 in regulars])
        for a in regulars:
            ac = self.atom_counts[a]
            if ac % 2 == 0:
                if sc <= reserved_salt:
                    # print('skipping invalid salt + atom')
                    continue
            for a_pos in self.available_atoms[a]:
                for s_pos in self.available_atoms[Atom.SALT]:
                    res.append((a_pos, s_pos))

        # salt with itself

        if sc >= reserved_salt + 2:
            salts = list(self.available_atoms[Atom.SALT])
            for i in range(len(salts)):
                for j in range(i+1, len(salts)):
                    res.append((salts[i], salts[j]))
        # else:
        #     print('skipping invalid salt+salt')

        return res


line_re = re.compile(r'^Hex\((-?\d+),\s*(-?\d+)\):\s*(\d+)$')


def load_state(file: str) -> GameState:
    board = {}
    with open(file, 'r') as f:
        for line in f.readlines():
            [[x, y, t]] = re.findall(line_re, line)
            # print(x, y, t)
            board[HexIndex(int(x), int(y))] = Atom(int(t))
    return GameState(board)


def _solve(s: GameState, acc: list[tuple[HexIndex, ...]]) -> list[tuple[HexIndex, ...]] | None:
    # win
    if len(s.board) == 0:
        return acc

    moves = s.get_moves()
    for move in moves:
        # apply move
        popped_atoms = {pos: s.pop_atom(pos) for pos in move}
        # try to progress
        seq = _solve(s, acc + [move])
        # restore move
        for pos, atom in popped_atoms.items():
            s.put_atom(pos, atom)
        # propagate win
        if seq is not None:
            return seq

    return None

def solve(s: GameState) -> list[tuple[HexIndex, ...]] | None:
    return _solve(s, [])

def print_solution(s: GameState, seq: list[tuple[HexIndex, ...]] ):
    for move in seq:
        print(" + ".join([f"{s.board[pos].name}({pos.x:3}, {pos.y:3})" for pos in move]))

if __name__ == '__main__':
    state_path = sys.argv[1]
    st = load_state(state_path)
    # print(st)
    # moves = st.get_moves()
    # print('\nMoves:', moves)
    sol = solve(st)
    print('Solution:')
    print_solution(st, sol)