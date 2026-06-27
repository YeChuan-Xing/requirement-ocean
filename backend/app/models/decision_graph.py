"""DecisionGraph — V1: 决策依赖图建模。

支持决策间的依赖关系建模，提供依赖添加、路径查找、环检测等功能。
"""

from __future__ import annotations

from collections import deque


# ---------------------------------------------------------------------------
# DecisionGraph
# ---------------------------------------------------------------------------

class DecisionGraph:
    """有向图，节点 = decision_id，边 = 依赖关系（A → B 表示 B 依赖 A）。"""

    def __init__(self) -> None:
        # adjacency: {from_id: [(to_id, condition)]}
        self._edges: dict[str, list[tuple[str, str]]] = {}
        # reverse adjacency for path finding
        self._reverse: dict[str, list[tuple[str, str]]] = {}
        # all nodes seen
        self._nodes: set[str] = set()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_node(self, decision_id: str) -> None:
        """注册一个决策节点（可选，add_dependency 会自动注册）。"""
        self._nodes.add(decision_id)

    def add_dependency(
        self,
        from_id: str,
        to_id: str,
        condition: str = "",
    ) -> None:
        """添加一条依赖边: from_id → to_id（to_id 依赖 from_id 的结果）。

        Args:
            from_id: 前置决策 ID
            to_id: 后续决策 ID（依赖前置决策完成）
            condition: 依赖条件描述（可选）
        """
        self._nodes.add(from_id)
        self._nodes.add(to_id)
        self._edges.setdefault(from_id, []).append((to_id, condition))
        self._reverse.setdefault(to_id, []).append((from_id, condition))

    def remove_edge(self, from_id: str, to_id: str) -> None:
        """移除一条依赖边。"""
        edges = self._edges.get(from_id, [])
        self._edges[from_id] = [(t, c) for t, c in edges if t != to_id]
        rev = self._reverse.get(to_id, [])
        self._reverse[to_id] = [(f, c) for f, c in rev if f != from_id]

    def get_prerequisites(self, decision_id: str) -> list[tuple[str, str]]:
        """获取某决策的所有前置依赖。"""
        return self._reverse.get(decision_id, [])

    def get_dependents(self, decision_id: str) -> list[tuple[str, str]]:
        """获取依赖某决策的所有下游决策。"""
        return self._edges.get(decision_id, [])

    def find_path(self, start: str, end: str) -> list[str]:
        """BFS 查找从 start 到 end 的一条路径。

        Returns:
            路径列表 [start, ..., end]；若无路径返回空列表。
        """
        if start not in self._nodes or end not in self._nodes:
            return []
        visited: set[str] = {start}
        queue: deque[tuple[str, list[str]]] = deque([(start, [start])])
        while queue:
            current, path = queue.popleft()
            for neighbor, _ in self._edges.get(current, []):
                if neighbor == end:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        return []

    def detect_cycle(self) -> list[list[str]]:
        """检测图中所有环。

        Returns:
            环列表，每个环为一组 decision_id 列表。无环返回空列表。
        """
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[str, int] = {n: WHITE for n in self._nodes}
        parent: dict[str, str | None] = {n: None for n in self._nodes}
        cycles: list[list[str]] = []

        def _dfs(u: str) -> None:
            color[u] = GRAY
            for v, _ in self._edges.get(u, []):
                if v not in color:
                    color[v] = WHITE
                    parent[v] = None
                if color[v] == GRAY:
                    # 发现环，回溯构建环路径
                    cycle = [v, u]
                    w = u
                    while w != v and parent.get(w) is not None:
                        w = parent[w]
                        if w is not None:
                            cycle.append(w)
                        else:
                            break
                    cycle.reverse()
                    cycles.append(cycle)
                elif color[v] == WHITE:
                    parent[v] = u
                    _dfs(v)
            color[u] = BLACK

        for node in self._nodes:
            if color.get(node, WHITE) == WHITE:
                _dfs(node)

        return cycles

    def topological_sort(self) -> list[str]:
        """返回拓扑排序（依赖先于依赖者）。有环时可能不完整。"""
        visited: set[str] = set()
        result: list[str] = []

        def _dfs(u: str) -> None:
            visited.add(u)
            for v, _ in self._edges.get(u, []):
                if v in self._nodes and v not in visited:
                    _dfs(v)
            result.append(u)

        for node in self._nodes:
            if node not in visited:
                _dfs(node)
        result.reverse()
        return result

    @property
    def nodes(self) -> list[str]:
        return list(self._nodes)

    @property
    def edges(self) -> dict[str, list[tuple[str, str]]]:
        return {k: list(v) for k, v in self._edges.items()}

    def to_dict(self) -> dict:
        """序列化为可 JSON 序列化的 dict。"""
        return {
            "nodes": list(self._nodes),
            "edges": {
                from_id: [{"to": to_id, "condition": cond} for to_id, cond in targets]
                for from_id, targets in self._edges.items()
            },
        }

    @classmethod
    def from_dependency_graph(
        cls,
        dependency_graph: dict[str, str],
    ) -> DecisionGraph:
        """从 Decision.dependency_graph 构建图。

        dependency_graph: {from_decision_id: prerequisite_status}
        表示当前决策依赖 from_decision_id，且需要其达到 prerequisite_status。
        """
        graph = cls()
        for from_id, _status in dependency_graph.items():
            graph.add_node(from_id)
        return graph

    @classmethod
    def from_dict(cls, data: dict) -> DecisionGraph:
        """从 to_dict() 输出的 dict 重建。"""
        graph = cls()
        for node_id in data.get("nodes", []):
            graph.add_node(node_id)
        for from_id, targets in data.get("edges", {}).items():
            for t in targets:
                graph.add_dependency(from_id, t["to"], t.get("condition", ""))
        return graph

    def get_closure_status(
        self,
        decision_id: str,
        completed_decisions: set[str],
    ) -> tuple[bool, list[str]]:
        """检查某决策的前置依赖是否全部完成。

        Args:
            decision_id: 要检查的决策 ID
            completed_decisions: 已完成的决策 ID 集合

        Returns:
            (all_ready, missing_ids)
        """
        missing: list[str] = []
        for prereq_id, _ in self.get_prerequisites(decision_id):
            if prereq_id not in completed_decisions:
                missing.append(prereq_id)
        return len(missing) == 0, missing
