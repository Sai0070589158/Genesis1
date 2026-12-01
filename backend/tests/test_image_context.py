import unittest
from types import SimpleNamespace

from app.agents.code_generator import _validate_image_context
from app.agents.planner import PlannerResponseError
from app.schemas import GeneratedFile


class GeneratedImageContextTests(unittest.TestCase):
    def setUp(self):
        self.restaurant_plan = SimpleNamespace(site_type="Restaurant website")

    def file_with_image(self, url):
        return [
            GeneratedFile(
                path="src/App.jsx",
                content=f'const image = "{url}";',
            )
        ]

    def test_allows_verified_food_image(self):
        _validate_image_context(
            self.file_with_image(
                "https://images.pexels.com/photos/28075291/pexels-photo-28075291/free-photo-of-samosa.jpeg"
            ),
            self.restaurant_plan,
        )

    def test_allows_verified_food_unsplash_image(self):
        _validate_image_context(
            self.file_with_image(
                "https://images.unsplash.com/photo-1414235077428-338989a2e8c0"
            ),
            self.restaurant_plan,
        )

    def test_rejects_fashion_image_on_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "fashion"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-1490481651871-ab68de25d43d"
                ),
                self.restaurant_plan,
            )

    def test_rejects_technology_image_on_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "technology"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-1518770660439-4636190af475"
                ),
                self.restaurant_plan,
            )

    def test_rejects_restaurant_interior_for_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "restaurant-interior"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4"
                ),
                self.restaurant_plan,
            )

    def test_rejects_unknown_unsplash_asset_on_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "not in the approved"):
            _validate_image_context(
                self.file_with_image("https://images.unsplash.com/photo-9999999999999"),
                self.restaurant_plan,
            )

    def test_does_not_apply_food_filter_to_non_food_site(self):
        _validate_image_context(
            self.file_with_image(
                "https://images.unsplash.com/photo-1518770660439-4636190af475"
            ),
            SimpleNamespace(site_type="Technology portfolio"),
        )


if __name__ == "__main__":
    unittest.main()
