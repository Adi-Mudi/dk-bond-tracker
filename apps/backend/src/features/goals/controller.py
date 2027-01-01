from backend.src.features.goals.schemas import goal_body, goal_detail_body, goals_body
from backend.src.features.goals.service import GoalsService, Shown, etag
from backend.src.shared.http.writes import Replays, json_body
from backend.src.shared.web import Flask, Response, g, jsonify, request

OPERATIONS = {
    "getGoals": ("GET", "/goals"),
    "createGoal": ("POST", "/goals"),
    "getGoalDetail": ("GET", "/goals/{goalId}"),
    "updateGoal": ("PATCH", "/goals/{goalId}"),
    "archiveGoal": ("POST", "/goals/{goalId}/archive"),
    "restoreGoal": ("POST", "/goals/{goalId}/restore"),
}


def add_goals(app: Flask, service: GoalsService, replays: Replays) -> None:
    @app.get("/goals", endpoint="getGoals")
    def get_goals() -> Response:
        return jsonify(goals_body(service.get_goals(**g.query)))

    @app.get("/goals/<goalId>", endpoint="getGoalDetail")
    def get_goal_detail(goalId: str) -> Response:
        found = service.get_goal_detail(goalId)
        answer = jsonify(goal_detail_body(found))
        answer.headers["ETag"] = etag(found.shown.goal)
        return answer

    @app.post("/goals", endpoint="createGoal")
    @replays.once
    def create_goal() -> Response:
        made = service.create_goal(json_body("createGoal"))
        answer = changed(made)
        answer.status_code = 201
        answer.headers["Location"] = f"/goals/{made.goal.row}"
        return answer

    @app.patch("/goals/<goalId>", endpoint="updateGoal")
    @replays.once
    def update_goal(goalId: str) -> Response:
        return changed(service.update_goal(goalId, json_body("updateGoal"), request.headers.get("If-Match")))

    @app.post("/goals/<goalId>/archive", endpoint="archiveGoal")
    @replays.once
    def archive_goal(goalId: str) -> Response:
        return jsonify(goal_body(service.archive_goal(goalId)))

    @app.post("/goals/<goalId>/restore", endpoint="restoreGoal")
    @replays.once
    def restore_goal(goalId: str) -> Response:
        return jsonify(goal_body(service.restore_goal(goalId)))


def changed(one: Shown) -> Response:
    answer = jsonify(goal_body(one))
    answer.headers["ETag"] = etag(one.goal)
    return answer
