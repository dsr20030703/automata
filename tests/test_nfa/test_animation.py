"""Animation-centric NFA tests."""

import unittest
from unittest.mock import patch

from automata.fa.animation import _FAGraph, _NFAAnimation
from automata.fa.nfa import NFA
from tests.optional import VISUAL_OK, VISUAL_SKIP_REASON
from tests.test_nfa.base import NFATestCase


@unittest.skipIf(not VISUAL_OK, VISUAL_SKIP_REASON)
class TestNFAAnimation(NFATestCase):
    """Ensure NFA animation internals are constructed correctly."""

    def test_nfa_animation_init(self) -> None:
        scene = _NFAAnimation(self.nfa, "ab")
        self.assertIsInstance(scene.nfa_graph, _FAGraph)
        self.assertEqual(scene.input_str, "ab")

    def test_nfa_animation_setup(self) -> None:
        scene = _NFAAnimation(self.nfa, "ab")
        with patch.object(scene, "add") as mock_add:
            scene.setup()
            self.assertEqual(mock_add.call_count, 2)

    def test_nfa_animation_construct_accepted(self) -> None:
        # "a" goes q0->q1, then lambda to q2. Final states {"q1"}.
        # current_states {"q1", "q2"}, not disjoint from {"q1"} -> accepted.
        scene = _NFAAnimation(self.nfa, "a")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()

    def test_nfa_animation_construct_rejected_empty(self) -> None:
        # "" stays in q0. Disjoint from {"q1"} -> rejected.
        scene = _NFAAnimation(self.nfa, "")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()

    def test_nfa_animation_construct_rejected_break(self) -> None:
        # "b" from q0 has no transitions. new_states is empty.
        # current_states becomes empty -> breaks -> rejected.
        scene = _NFAAnimation(self.nfa, "b")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()

    def test_nfa_animation_construct_lambda_initial(self) -> None:
        # NFA with lambda transition from initial state
        nfa_lambda = NFA(
            states={"q0", "q1"},
            input_symbols={"a"},
            transitions={
                "q0": {"": {"q1"}},
                "q1": {"a": {"q1"}},
            },
            initial_state="q0",
            final_states={"q1"},
        )
        scene = _NFAAnimation(nfa_lambda, "a")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()

    def test_nfa_animation_construct_lambda_loop(self) -> None:
        # NFA where a lambda transition reaches an already-visited state
        nfa_lambda_loop = NFA(
            states={"q0", "q1", "q2"},
            input_symbols={"a"},
            transitions={
                "q0": {"": {"q1", "q2"}},
                "q1": {"": {"q2"}},
                "q2": {"a": {"q2"}},
            },
            initial_state="q0",
            final_states={"q2"},
        )
        scene = _NFAAnimation(nfa_lambda_loop, "a")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()
