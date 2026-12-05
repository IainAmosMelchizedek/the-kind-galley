"""Check that incomplete issue data is held rather than invented."""

import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("issue_recipe", Path("scripts/issue_recipe.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class IssueRecipeTests(unittest.TestCase):
    def test_incomplete_issue_requests_specific_details(self):
        _, questions = module.make_recipe({"Recipe title": "Soup"}, 4)
        self.assertTrue(any("quantities" in question for question in questions))
        self.assertTrue(any("directions" in question for question in questions))

    def test_complete_recipe_keeps_variation_separate_and_permalink_stable(self):
        data = {"Recipe title": "Soup", "Yield": "4 servings", "Ingredients": "- 1 cup beans",
                "Directions": "1. Heat the beans.", "Collections": "- [x] Soups & Stews",
                "Next time": "Use lentils.", "Publication confirmation": "- [x] " + module.CONFIRMATION}
        recipe, questions = module.make_recipe(data, 7)
        self.assertEqual(questions, [])
        self.assertEqual(recipe["ingredients"], ["1 cup beans"])
        self.assertEqual(recipe["next_time"], "Use lentils.")
        self.assertEqual(recipe["permalink"], "/recipes/galley-issue-7/")
        self.assertEqual(recipe["yield"], "4 servings")

    def test_complete_recipe_can_omit_yield(self):
        data = {"Recipe title": "Soup", "Ingredients": "- 1 cup beans",
                "Directions": "1. Heat the beans.", "Collections": "- [x] Soups & Stews",
                "Publication confirmation": "- [x] " + module.CONFIRMATION}
        recipe, questions = module.make_recipe(data, 8)
        self.assertEqual(questions, [])
        self.assertNotIn("yield", recipe)

    def test_removed_collection_is_rejected(self):
        data = {"Recipe title": "Soup", "Ingredients": "- 1 cup beans",
                "Directions": "1. Heat the beans.", "Collections": "- [x] Pressure Cooker",
                "Publication confirmation": "- [x] " + module.CONFIRMATION}
        _, questions = module.make_recipe(data, 9)
        self.assertTrue(any("listed collections" in question for question in questions))

    def test_beyond_the_pot_collection_and_equipment_note_are_preserved(self):
        data = {"Recipe title": "Oven Loaf", "Ingredients": "- 1 cup flour",
                "Directions": "1. Bake it.", "Collections": "- [x] Beyond the Pot",
                "Equipment": "Made in the oven, not the Instant Pot.",
                "Publication confirmation": "- [x] " + module.CONFIRMATION}
        recipe, questions = module.make_recipe(data, 10)
        self.assertEqual(questions, [])
        self.assertEqual(recipe["collections"], ["Beyond the Pot"])
        self.assertEqual(recipe["equipment"], "Made in the oven, not the Instant Pot.")

    def test_bowls_is_a_valid_collection(self):
        data = {"Recipe title": "Bowl", "Ingredients": "- 1 cup beans",
                "Directions": "1. Heat the beans.", "Collections": "- [x] Bowls",
                "Publication confirmation": "- [x] " + module.CONFIRMATION}
        recipe, questions = module.make_recipe(data, 11)
        self.assertEqual(questions, [])
        self.assertEqual(recipe["collections"], ["Bowls"])


if __name__ == "__main__":
    unittest.main()
