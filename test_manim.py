from unittest.mock import patch
from automata.fa.dfa import DFA
from automata.fa.animation import _DFAAnimation

dfa = DFA(
    states={"q0", "q1", "q2"},
    input_symbols={"0", "1"},
    transitions={
        "q0": {"0": "q0", "1": "q1"},
        "q1": {"0": "q0", "1": "q2"},
        "q2": {"0": "q2", "1": "q1"},
    },
    initial_state="q0",
    final_states={"q1"},
)

with patch.object(_DFAAnimation, "play"), patch.object(_DFAAnimation, "wait"), patch.object(_DFAAnimation, "add"):
    scene = _DFAAnimation(dfa, "01")
    scene.setup()
    scene.construct()
print("mocked construct done")
