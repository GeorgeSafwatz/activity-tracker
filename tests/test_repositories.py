from datetime import date
from pathlib import Path

from app.data.activity_repo import ActivityRepository
from app.data.category_repo import CategoryRepository
from app.data.database import Database


def test_default_categories_seeded(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    db.initialize()
    cat_repo = CategoryRepository(db)

    names = [c.name for c in cat_repo.get_all()]
    assert "Study" in names
    assert "Workout" in names
    assert "Watching Videos" in names


def test_activity_crud_and_safe_category_delete(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    db.initialize()
    cat_repo = CategoryRepository(db)
    act_repo = ActivityRepository(db)

    custom = cat_repo.create("Reading", "#14B8A6")
    today = date.today()

    created = act_repo.create(
        title="Clean Architecture Ch. 1",
        category_id=custom.id,
        duration_seconds=2700,
        activity_date=today,
        note="Great chapter",
    )
    assert created.category_name == "Reading"
    assert len(act_repo.get_by_date(today)) == 1

    # Cannot delete a category that still has logged activities
    assert cat_repo.delete(custom.id) is False

    # Delete activity first, then category deletion succeeds
    assert act_repo.delete(created.id) is True
    assert cat_repo.delete(custom.id) is True