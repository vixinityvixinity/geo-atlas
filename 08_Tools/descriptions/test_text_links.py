#!/usr/bin/env python3
"""Rules of the in-text concept linker on small made-up concepts. No model calls, no Core data."""
import unittest

import text_links as T


def concept(cid, label, *aliases):
    return {"id": cid, "label": {"en": label}, "aliases": list(aliases)}


CONCEPTS = [concept("R", "Renewable resource"), concept("N", "Nonrenewable resource"),
            concept("I", "Igneous rock"), concept("M", "Metamorphic rock"), concept("W", "Wind"),
            concept("SL", "Sea level"), concept("E", "Economy")]


def linked(text, here="X", synonyms=frozenset()):
    pattern, by_key, name_of = T.matcher(CONCEPTS, synonyms)
    near = {c["id"] for c in CONCEPTS}
    return [(text[s:e], t) for s, e, t in T.find_links(here, text, pattern, by_key, name_of, near)]


class Linker(unittest.TestCase):
    def test_hyphenated_term_is_linked_whole_to_its_own_concept(self):
        self.assertEqual(linked("Renewable resources or non-renewable resources."),
                         [("Renewable resources", "R"), ("non-renewable resources", "N")])

    def test_shared_last_word_counts_as_a_mention(self):
        self.assertEqual(linked("Either renewable or non-renewable resources."),
                         [("renewable", "R"), ("non-renewable resources", "N")])
        self.assertEqual(linked("Igneous and metamorphic rocks."), [("Igneous", "I"), ("metamorphic rocks", "M")])

    def test_never_part_of_a_hyphenated_word(self):
        self.assertEqual(linked("A semi-wind, a wind-like shape."), [])

    def test_space_hyphen_and_ies(self):
        self.assertEqual(linked("Sea-level data for economies."), [("Sea-level", "SL"), ("economies", "E")])

    def test_first_mention_only_and_not_itself(self):
        self.assertEqual(linked("Wind, then wind again."), [("Wind", "W")])
        self.assertEqual(linked("A non-renewable resource.", here="N"), [])

    def test_provisional_synonyms_are_not_linked(self):
        CONCEPTS.append(concept("S", "Soil", "ground"))
        try:
            self.assertEqual(linked("On the ground.", synonyms={("S", "ground")}), [])
        finally:
            CONCEPTS.pop()


if __name__ == "__main__":
    unittest.main()
