import unittest
from types import SimpleNamespace

from app.agents.code_generator import (
    FOOD_DISH_IMAGE_URLS,
    HOSPITALITY_IMAGE_URLS,
    FITNESS_IMAGE_URLS,
    SALON_IMAGE_URLS,
    BLOOD_BANK_IMAGE_URLS,
    _repair_food_image_context,
    _repair_hospitality_image_context,
    _repair_vertical_image_context,
)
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

    def repaired_content(self, url, label):
        files = _repair_food_image_context(
            self.file_with_image(url, label),
            self.restaurant_plan,
        )
        return files[0].content

    def test_keeps_samosa_photo_for_samosa(self):
        url = (
            "https://images.pexels.com/photos/28075291/"
            "pexels-photo-28075291/free-photo-of-samosa.jpeg"
        )
        self.assertIn(url, self.repaired_content(url, "Samosa"))

    def test_keeps_paneer_photo_for_paneer_tikka(self):
        url = "https://images.pexels.com/photos/3928854/pexels-photo-3928854.png"
        self.assertIn(url, self.repaired_content(url, "Paneer Tikka"))

    def test_keeps_chai_photo_for_masala_chai(self):
        url = (
            "https://images.pexels.com/photos/36326292/"
            "pexels-photo-36326292/free-photo-of-steaming-glass-of-indian-masala-chai-on-table.jpeg"
        )
        self.assertIn(url, self.repaired_content(url, "Masala Chai"))

    def test_replaces_samosa_photo_with_paneer_photo_for_paneer_tikka(self):
        samosa_url = (
            "https://images.pexels.com/photos/28075291/"
            "pexels-photo-28075291/free-photo-of-samosa.jpeg"
        )
        content = self.repaired_content(samosa_url, "Paneer Tikka")

        self.assertIn(FOOD_DISH_IMAGE_URLS["paneer"], content)
        self.assertNotIn(samosa_url, content)

    def test_replaces_hotel_photo_with_matching_samosa_photo(self):
        hotel_url = "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b"
        content = self.repaired_content(hotel_url, "Samosa")

        self.assertIn(FOOD_DISH_IMAGE_URLS["samosa"], content)
        self.assertNotIn(hotel_url, content)

    def test_replaces_fashion_photo_with_food_illustration(self):
        fashion_url = "https://images.unsplash.com/photo-1490481651871-ab68de25d43d"
        content = self.repaired_content(fashion_url, "Mango Lassi")

        self.assertNotIn(fashion_url, content)
        self.assertIn("data:image/svg+xml;charset=UTF-8,", content)
        self.assertIn("Mango%20Lassi", content)

    def test_replaces_technology_photo_with_food_illustration(self):
        technology_url = "https://images.unsplash.com/photo-1518770660439-4636190af475"
        content = self.repaired_content(technology_url, "Masala Dosa")

        self.assertNotIn(technology_url, content)
        self.assertIn("data:image/svg+xml;charset=UTF-8,", content)

    def test_replaces_restaurant_interior_when_used_for_a_dish(self):
        interior_url = "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4"
        content = self.repaired_content(interior_url, "Paneer Tikka")

        self.assertIn(FOOD_DISH_IMAGE_URLS["paneer"], content)
        self.assertNotIn(interior_url, content)

    def test_replaces_generic_food_photo_with_specific_dish_photo(self):
        generic_url = "https://images.unsplash.com/photo-1414235077428-338989a2e8c0"
        content = self.repaired_content(generic_url, "Samosa")

        self.assertIn(FOOD_DISH_IMAGE_URLS["samosa"], content)
        self.assertNotIn(generic_url, content)

    def test_replaces_unknown_image_for_unmapped_dish_with_illustration(self):
        unknown_url = "https://images.unsplash.com/photo-9999999999999"
        content = self.repaired_content(unknown_url, "Mango Lassi")

        self.assertNotIn(unknown_url, content)
        self.assertIn("data:image/svg+xml;charset=UTF-8,", content)

    def test_does_not_change_non_food_website_images(self):
        url = "https://images.unsplash.com/photo-1518770660439-4636190af475"
        files = self.file_with_image(url, "Circuit board")

        repaired = _repair_food_image_context(
            files,
            SimpleNamespace(site_type="Technology portfolio"),
        )

        self.assertEqual(repaired[0].content, files[0].content)


class GeneratedHospitalityImageContextTests(unittest.TestCase):
    def setUp(self):
        self.hotel_plan = SimpleNamespace(site_type="Luxury hotel booking website")

    def repair(self, label, url):
        generated = [
            GeneratedFile(
                path="src/pages/Rooms.jsx",
                content=f'const room = {{ name: "{label}", image: "{url}" }};',
            )
        ]
        return _repair_hospitality_image_context(generated, self.hotel_plan)[0].content

    def test_replaces_restaurant_photo_on_ocean_view_suite_card(self):
        food_url = "https://images.unsplash.com/photo-1414235077428-338989a2e8c0"
        content = self.repair("Ocean View Suite", food_url)

        self.assertIn(HOSPITALITY_IMAGE_URLS["suite"], content)
        self.assertNotIn(food_url, content)

    def test_replaces_salad_photo_on_garden_villa_card(self):
        food_url = "https://images.unsplash.com/photo-1540189549336-e6e99c3679fe"
        content = self.repair("Garden Villa", food_url)

        self.assertIn(HOSPITALITY_IMAGE_URLS["villa"], content)
        self.assertNotIn(food_url, content)

    def test_preserves_approved_resort_hero_image(self):
        resort_url = "https://images.unsplash.com/photo-1566073771259-6a8506099945"
        files = [
            GeneratedFile(
                path="src/App.jsx",
                content=f'const hero = {{ image: "{resort_url}" }};',
            )
        ]

        repaired = _repair_hospitality_image_context(files, self.hotel_plan)

        self.assertIn(resort_url, repaired[0].content)

    def test_preserves_matching_hotel_room_photo(self):
        room_url = HOSPITALITY_IMAGE_URLS["suite"]
        content = self.repair("Ocean View Suite", room_url)

        self.assertIn(room_url, content)

    def test_does_not_change_non_hospitality_website_images(self):
        food_url = "https://images.unsplash.com/photo-1414235077428-338989a2e8c0"
        files = [
            GeneratedFile(
                path="src/App.jsx",
                content=f'const image = "{food_url}";',
            )
        ]

        repaired = _repair_hospitality_image_context(
            files,
            SimpleNamespace(site_type="Restaurant website"),
        )

        self.assertEqual(repaired[0].content, files[0].content)


class GeneratedVerticalImageContextTests(unittest.TestCase):
    def repair(self, site_type, label, url):
        files = [
            GeneratedFile(
                path="src/App.jsx",
                content=f'const card = {{ title: "{label}", image: "{url}" }};',
            )
        ]
        repaired = _repair_vertical_image_context(
            files,
            SimpleNamespace(site_type=site_type),
        )
        return repaired[0].content

    def test_gym_replaces_a_fashion_photo_with_strength_training(self):
        fashion_url = "https://images.unsplash.com/photo-1490481651871-ab68de25d43d"
        content = self.repair("Premium gym and fitness website", "Strength Training", fashion_url)

        self.assertIn(FITNESS_IMAGE_URLS["strength"], content)
        self.assertNotIn(fashion_url, content)

    def test_gym_preserves_a_matching_gym_interior_photo(self):
        url = FITNESS_IMAGE_URLS["interior"]
        content = self.repair("Fitness center", "Gym Interior", url)

        self.assertIn("photo-1775993167571-cd1ff4cadada", content)

    def test_salon_replaces_a_travel_photo_with_a_haircut_photo(self):
        travel_url = "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee"
        content = self.repair("Luxury hair salon", "Haircut Service", travel_url)

        self.assertIn(SALON_IMAGE_URLS["haircut"], content)
        self.assertNotIn(travel_url, content)

    def test_salon_preserves_a_matching_interior_photo(self):
        url = SALON_IMAGE_URLS["interior"]
        content = self.repair("Hair salon", "Salon Interior", url)

        self.assertIn("photo-1781450090585-1a511b7066d9", content)

    def test_blood_bank_replaces_a_generic_photo_with_a_blood_donor_photo(self):
        generic_url = "https://images.unsplash.com/photo-1498050108023-c5249f4df085"
        content = self.repair("Blood Bank Management System", "Blood Donation Camp", generic_url)

        self.assertIn(BLOOD_BANK_IMAGE_URLS["donor"], content)
        self.assertNotIn(generic_url, content)

    def test_blood_bank_uses_lab_image_for_testing_sections(self):
        generic_url = "https://images.unsplash.com/photo-1498050108023-c5249f4df085"
        content = self.repair("Blood donation center", "Laboratory Testing", generic_url)

        self.assertIn(BLOOD_BANK_IMAGE_URLS["laboratory"], content)

    def test_non_supported_vertical_is_unchanged(self):
        url = "https://images.unsplash.com/photo-1490481651871-ab68de25d43d"
        files = [
            GeneratedFile(
                path="src/App.jsx",
                content=f'const hero = {{ image: "{url}" }};',
            )
        ]

        repaired = _repair_vertical_image_context(
            files,
            SimpleNamespace(site_type="Technology portfolio"),
        )

        self.assertEqual(repaired[0].content, files[0].content)


if __name__ == "__main__":
    unittest.main()
