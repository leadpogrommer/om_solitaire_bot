import sys

from clicker import Clicker
from solver import load_state, solve, print_solution

def do_one_game(clk: Clicker):
    while True:
        print()
        clk.new_game()
        state = load_state('/tmp/solitaire_dump.txt')
        solution = solve(state)
        if solution is None:
            print('Unable to solve, resetting :(')
            continue
        break
    print('Solved! :)')
    print_solution(state, solution)

    for move in solution:
        for pos in move:
            clk.click_atom(pos)


if __name__ == '__main__':
    clicker = Clicker()
    clicker.init_win()

    n_times = int(sys.argv[1])

    for i in range(n_times):
        do_one_game(clicker)

