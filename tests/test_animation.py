import manim
from manim.utils.testing.frames_comparison import frames_comparison

from automata.fa.animation import _FAGraph
from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

__module_test__ = "animation"

dfa = DFA(
    states={"q0", "q1", "q2", "q3"},
    input_symbols={"0", "1"},
    transitions={
        "q0": {"0": "q2", "1": "q1"},
        "q1": {},
        "q2": {"0": "q3", "1": "q1"},
        "q3": {"0": "q2", "1": "q1"},
    },
    initial_state="q0",
    final_states={"q3"},
    allow_partial=True,
)

nfa = NFA(
    states={"q0", "q1", "q2", "q3"},
    input_symbols={"0", "1"},
    transitions={
        "q0": {"": {"q1"}},
        "q1": {"0": {"q0", "q3"}, "1": {"q2", "q3"}},
        "q2": {"0": {"q3"}},
        "q3": {"0": {"q0"}, "1": {"q0"}},
    },
    initial_state="q0",
    final_states={"q0", "q2"},
)


@frames_comparison
def test_dfa_graph(scene: manim.Scene):
    scene.add(_FAGraph(dfa).graph)


@frames_comparison
def test_nfa_graph(scene: manim.Scene):
    scene.add(_FAGraph(nfa).graph)
