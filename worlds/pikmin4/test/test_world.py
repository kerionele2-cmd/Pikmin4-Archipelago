from test.bases import WorldTestBase

from ..data import (AREAS, CANDIDATES, CAVES, CAVE_ACCESS, GOAL_LOCATION, ITEM_IDS, LOCATION_IDS,
                    PASS_NAMES, PROGRESSIVE_AREA, TREASURES, TREASURE_TOKEN, VICTORY, cave_key,
                    exploration_location_name, treasure_location_name)


class TestPikmin4World(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "all_areas", "goal": "unlock_areas"}

    def test_initial_access(self) -> None:
        state = self.multiworld.state
        for area in AREAS:
            with self.subTest(area=area.name):
                self.assertEqual(self.can_reach_region(area.name), area.pass_name is None)
        self.assertFalse(self.world.get_location(GOAL_LOCATION).can_reach(state))

    def test_passes_unlock_only_their_areas(self) -> None:
        for area in AREAS[1:]:
            with self.subTest(area=area.name):
                items = self.collect_by_name(area.pass_name)
                self.assertTrue(self.can_reach_region(area.name))
                self.assertFalse(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))
                self.remove(items)

    def test_goal_requires_all_passes(self) -> None:
        self.collect_by_name(PASS_NAMES)
        self.assertTrue(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))
        self.assertEqual(self.world.get_location(GOAL_LOCATION).item.name, VICTORY)

    def test_catalog_ids_unique(self) -> None:
        self.assertEqual(len(set(ITEM_IDS.values())), len(ITEM_IDS))
        self.assertEqual(len(set(LOCATION_IDS.values())), len(LOCATION_IDS))
        self.assertTrue(set(ITEM_IDS.values()).isdisjoint(LOCATION_IDS.values()))
        self.assertEqual(len(TREASURES), 90)
        self.assertEqual(len({t["id"] for t in TREASURES}), len(TREASURES))


class TestLimitedScope(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "first_two"}

    def test_only_selected_areas_are_in_pool(self) -> None:
        areas = {area.name for area in self.world.active_areas()}
        self.assertEqual(len(self.multiworld.itempool), 1 + sum(t["area"] in areas for t in TREASURES))
        self.assertEqual(len(self.world.active_passes()), 1)
        self.assertTrue(self.can_reach_region(AREAS[0].name))
        self.assertNotIn(AREAS[2].name, {region.name for region in self.multiworld.regions})


class TestExtendedCatalog(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "all_areas", "include_olimar": True,
               "include_caves": True, "include_command_post": True}

    def test_all_candidates_are_included(self) -> None:
        self.assertEqual(len(CANDIDATES), 429)
        self.assertEqual(len(self.world.active_treasures()), 519)
        self.assertEqual(len(self.multiworld.itempool), 520)
        self.assertGreaterEqual(len(LOCATION_IDS), 520)
        self.assertIn(CAVE_ACCESS, self.world.active_passes())


class TestTreasureGoal(WorldTestBase):
    game = "Pikmin 4"
    options = {"goal": "treasure_hunt", "treasure_goal_percentage": 50,
               "randomizer": "local_progression"}

    def test_goal_requires_tokens(self) -> None:
        tokens = self.get_items_by_name(TREASURE_TOKEN)
        self.assertEqual(len(tokens), self.world.goal_token_count())
        self.collect(tokens[:-1])
        self.assertFalse(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))
        self.collect(tokens[-1])
        self.assertTrue(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))

    def test_progression_is_local(self) -> None:
        self.assertTrue(set(self.world.active_passes()) <= self.world.options.local_items.value)


class TestFullTreasureGoal(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "first_two", "goal": "treasure_hunt", "treasure_goal_percentage": 100}

    def test_all_available_slots_are_accounted_for(self) -> None:
        self.assertEqual(self.world.goal_token_count() + len(self.world.active_passes()),
                         len(self.multiworld.itempool))


class TestIndividualCaveKeys(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "all_areas", "include_caves": True, "individual_cave_keys": True}

    def test_cave_requires_key_and_parent_area(self) -> None:
        treasure = next(t for t in self.world.active_treasures()
                        if t.get("kind") == "cave" and t["group"] == "Cave006")
        location = self.world.get_location(treasure_location_name(treasure))
        self.assertFalse(location.can_reach(self.multiworld.state))
        self.collect_by_name(cave_key("Cave006"))
        self.assertFalse(location.can_reach(self.multiworld.state))
        self.collect_by_name("Blossoming Arcadia Pass")
        self.assertTrue(location.can_reach(self.multiworld.state))

    def test_keys_are_unique(self) -> None:
        self.assertEqual(len({cave_key(group) for group in CAVES}), len(CAVES))


class TestExploration(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "first_two", "include_caves": True, "individual_cave_keys": True,
               "exploration_checks": True, "wild_pikmin_checks": True}

    def test_discoveries_obey_area_and_cave_access(self) -> None:
        markers = self.world.active_exploration()
        self.assertTrue(markers)
        entrance = next(m for m in markers if m["kind"] == "entrances" and m["area"] == AREAS[1].name)
        location = self.world.get_location(exploration_location_name(entrance))
        self.assertFalse(location.can_reach(self.multiworld.state))
        self.collect_by_name(AREAS[1].pass_name)
        self.assertTrue(location.can_reach(self.multiworld.state))
        cave = next(m for m in markers if m["kind"] == "wild" and m["group"] == "Cave003")
        wild = self.world.get_location(exploration_location_name(cave))
        self.assertFalse(wild.can_reach(self.multiworld.state))
        self.collect_by_name(cave_key("Cave003"))
        self.assertTrue(wild.can_reach(self.multiworld.state))


class TestProgressiveAreas(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "all_areas", "area_unlocks": "progressive", "goal": "unlock_areas"}

    def test_sequential_access(self) -> None:
        items = self.get_items_by_name(PROGRESSIVE_AREA)
        self.collect(items[:1])
        self.assertTrue(self.can_reach_region(AREAS[1].name))
        self.assertFalse(self.can_reach_region(AREAS[2].name))
        self.assertFalse(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))
        self.collect(items[1:])
        self.assertTrue(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))


class TestStoryLogic(WorldTestBase):
    game = "Pikmin 4"
    options = {"area_scope": "all_areas", "include_caves": True, "individual_cave_keys": True,
               "story_logic": True, "goal": "expand_field"}

    def test_field_goal(self) -> None:
        from ..data import field_limit
        self.assertEqual(field_limit(0), 20)
        self.assertEqual(field_limit(8), 100)
        items = self.get_items_by_name("Flarlic")
        self.assertEqual(len(items), 8)
        self.collect(items[:-1])
        self.assertFalse(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))
        self.collect(items[-1:])
        self.assertTrue(self.world.get_location(GOAL_LOCATION).can_reach(self.multiworld.state))

    def test_cave_jump_requires_russ(self) -> None:
        treasure = next(t for t in self.world.active_treasures() if t.get("group") == "Cave004")
        location = self.world.get_location(treasure_location_name(treasure))
        self.collect_by_name(cave_key("Cave004"))
        self.assertFalse(location.can_reach(self.multiworld.state))
        self.collect_by_name("Russ Rescued")
        self.assertTrue(location.can_reach(self.multiworld.state))

    def test_night_requires_rescues(self) -> None:
        location = self.world.get_location("Night Expedition - Ancient Arches")
        self.assertFalse(location.can_reach(self.multiworld.state))
        self.collect_by_name(["Russ Rescued", "Dingo Rescued", "Yonny Rescued", "Leafling Rescued"])
        self.assertTrue(location.can_reach(self.multiworld.state))
