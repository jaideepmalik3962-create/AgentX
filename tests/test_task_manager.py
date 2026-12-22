import pytest

from services.task_manager import TaskManager


def test_create_task():

    manager = TaskManager()

    task_id = manager.create_task(
        title="Complete Digital Electronics",
        priority="High",
    )

    task = manager.get_task(task_id)

    assert task["title"] == "Complete Digital Electronics"
    assert task["priority"] == "High"
    assert task["status"] == "Pending"


def test_create_multiple_tasks():

    manager = TaskManager()

    manager.create_task("Maths Assignment")
    manager.create_task("Physics Revision")

    assert len(manager.get_all_tasks()) == 2


def test_empty_title():

    manager = TaskManager()

    with pytest.raises(ValueError):

        manager.create_task("")


def test_invalid_priority():

    manager = TaskManager()

    with pytest.raises(ValueError):

        manager.create_task(
            "Study",
            priority="Urgent",
        )


def test_update_task_status():

    manager = TaskManager()

    task_id = manager.create_task("Complete Assignment")

    manager.update_task_status(
        task_id,
        "Completed",
    )

    assert manager.get_task(task_id)["status"] == "Completed"


def test_invalid_status():

    manager = TaskManager()

    task_id = manager.create_task("Study")

    with pytest.raises(ValueError):

        manager.update_task_status(
            task_id,
            "Unknown",
        )


def test_filter_tasks_by_priority():

    manager = TaskManager()

    manager.create_task("Maths", priority="High")
    manager.create_task("Physics", priority="Low")

    tasks = manager.get_all_tasks(priority="High")

    assert len(tasks) == 1
    assert tasks[0]["title"] == "Maths"


def test_delete_task():

    manager = TaskManager()

    task_id = manager.create_task("Temporary Task")

    manager.delete_task(task_id)

    assert manager.get_all_tasks() == []


def test_task_persistence(tmp_path):

    db_path = tmp_path / "tasks.db"

    manager1 = TaskManager(db_path=db_path)

    task_id = manager1.create_task(
        "Prepare for Viva",
        priority="High",
    )

    manager2 = TaskManager(db_path=db_path)

    task = manager2.get_task(task_id)

    assert task["title"] == "Prepare for Viva"


def test_invalid_due_date():

    manager = TaskManager()

    with pytest.raises(ValueError):

        manager.create_task(
            "Submit Assignment",
            due_date="invalid-date",
        )


def test_update_task():

    manager = TaskManager()

    task_id = manager.create_task("Old Task")

    manager.update_task(
        task_id=task_id,
        title="Updated Task",
        description="Updated description",
        priority="High",
        due_date="2027-01-15",
    )

    task = manager.get_task(task_id)

    assert task["title"] == "Updated Task"
    assert task["description"] == "Updated description"
    assert task["priority"] == "High"
    assert task["due_date"] == "2027-01-15"


def test_clear_all_tasks():

    manager = TaskManager()

    manager.create_task("Task 1")
    manager.create_task("Task 2")

    manager.clear_all()

    assert manager.get_all_tasks() == []