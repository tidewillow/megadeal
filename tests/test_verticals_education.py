from megadeal.verticals_education import load_education, parse_front_matter, practice_questions


def test_markdown_paths_degree_sequence_and_zh_links():
    rows = load_education()
    degree = [row for row in rows if row["id"].startswith("degree-")]
    assert len(degree) == 28 and len({row["category"] for row in degree}) == 7
    assert all(row["university"] and row["course"] and row["license_scope"] for row in degree)
    assert degree[1]["prerequisites"] == [degree[0]["id"]]
    assert any(link["language"] == "zh" for row in rows for link in row.get("links", []))
    assert load_education(provider="GitHub", kind="formal-cert")
    old = next(row for row in rows if row["id"] == "awesome-courses")
    assert old["last_verified"] == "2023-05-04" and "No license" in old["license"]


def test_original_questions_cover_all_certifications():
    rows = practice_questions()
    assert {row["category"] for row in rows} == {"Foundations", "Actions", "Advanced Security", "Administration", "Copilot"}
    for row in rows:
        assert row["license"] == "CC0" and 0 <= row["answer_index"] < len(row["options"])
        assert not any(marker in row["question"].casefold() for marker in ("exam dump", "actual exam", "braindump", "leaked"))


def test_frontmatter_stdlib_parser():
    value = parse_front_matter('---\nprovider: "University"\nprerequisites: ["basics"]\n---\nBody')
    assert value["provider"] == "University" and value["prerequisites"] == ["basics"]
