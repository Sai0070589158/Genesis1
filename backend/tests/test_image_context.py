import unittest
from types import SimpleNamespace

from app.agents.code_generator import _validate_image_context
from app.agents.planner import PlannerResponseError
from app.schemas import GeneratedFile


class GeneratedImageContextTests(unittest.TestCase):
    def setUp(self):
        self.restaurant_plan = SimpleNamespace(site_type="Restaurant website")

    def file_with_image(self, url, label):
        return [
            GeneratedFile(
                path="src/App.jsx",
                content=f'const menuItem = {{ title: "{label}", image: "{url}" }};',
            )
        ]

    def test_allows_samosa_photo_for_samosa(self):
        _validate_image_context(
            self.file_with_image(
                "https://images.pexels.com/photos/28075291/pexels-photo-28075291/free-photo-of-samosa.jpeg",
                "Samosa",
            ),
            self.restaurant_plan,
        )

    def test_allows_paneer_photo_for_paneer_tikka(self):
        _validate_image_context(
            self.file_with_image(
                "https://images.pexels.com/photos/3928854/pexels-photo-3928854.png",
                "Paneer Tikka",
            ),
            self.restaurant_plan,
        )

    def test_allows_chai_photo_for_masala_chai(self):
        _validate_image_context(
            self.file_with_image(
                "https://images.pexels.com/photos/36326292/pexels-photo-36326292/free-photo-of-steaming-glass-of-indian-masala-chai-on-table.jpeg",
                "Masala Chai",
            ),
            self.restaurant_plan,
        )

    def test_rejects_samosa_photo_for_paneer_tikka(self):
        with self.assertRaisesRegex(PlannerResponseError, "not associated"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.pexels.com/photos/28075291/pexels-photo-28075291/free-photo-of-samosa.jpeg",
                    "Paneer Tikka",
                ),
                self.restaurant_plan,
            )

    def test_rejects_fashion_image_on_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "fashion"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-1490481651871-ab68de25d43d",
                    "Samosa",
                ),
                self.restaurant_plan,
            )

    def test_rejects_technology_image_on_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "technology"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-1518770660439-4636190af475",
                    "Masala Chai",
                ),
                self.restaurant_plan,
            )

    def test_rejects_restaurant_interior_for_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "restaurant-interior"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4",
                    "Paneer Tikka",
                ),
                self.restaurant_plan,
            )

    def test_rejects_generic_food_photo_for_named_dish(self):
        with self.assertRaisesRegex(PlannerResponseError, "food-general"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-1414235077428-338989a2e8c0",
                    "Samosa",
                ),
                self.restaurant_plan,
            )

    def test_rejects_unknown_unsplash_asset_on_food_site(self):
        with self.assertRaisesRegex(PlannerResponseError, "unapproved"):
            _validate_image_context(
                self.file_with_image(
                    "https://images.unsplash.com/photo-9999999999999",
                    "Samosa",
                ),
                self.restaurant_plan,
            )

    def test_does_not_apply_food_filter_to_non_food_site(self):
        _validate_image_context(
            self.file_with_image(
                "https://images.unsplash.com/photo-1518770660439-4636190af475",
                "Circuit board",
            ),
            SimpleNamespace(site_type="Technology portfolio"),
        )


if __name__ == "__main__":
    unittest.main()
