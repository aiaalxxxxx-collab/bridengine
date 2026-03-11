"""
BOSS 2: ECS ARCHITECT — Entity-Component-System.
Всё = Entity + Components. Единая архитектура для чатов, UI, браузера.
"""
import uuid
from typing import Any, Dict, Iterator, List, Optional, Set, Tuple, Type
from collections import defaultdict


class Component:
    """Базовый компонент — чистые данные."""
    pass


class Entity:
    __slots__ = ("id", "_components", "_tags")

    def __init__(self, entity_id: str = None):
        self.id = entity_id or str(uuid.uuid4())
        self._components: Dict[Type[Component], Component] = {}
        self._tags: Set[str] = set()

    def add(self, component: Component) -> "Entity":
        self._components[type(component)] = component
        return self

    def remove(self, comp_type: Type[Component]) -> Optional[Component]:
        return self._components.pop(comp_type, None)

    def get(self, comp_type: Type[Component]) -> Optional[Component]:
        return self._components.get(comp_type)

    def has(self, *comp_types: Type[Component]) -> bool:
        return all(ct in self._components for ct in comp_types)

    def tag(self, *tags: str) -> "Entity":
        self._tags.update(tags)
        return self

    def has_tag(self, t: str) -> bool:
        return t in self._tags

    @property
    def component_types(self) -> Set[Type[Component]]:
        return set(self._components.keys())

    def __repr__(self):
        comps = ", ".join(c.__name__ for c in self._components.keys())
        return f"Entity({self.id[:8]}.. [{comps}])"


class System:
    """Система — логика. Наследуй и переопредели update()."""
    required: List[Type[Component]] = []
    priority: int = 0

    def update(self, entities: List[Entity], dt: float):
        pass

    def on_entity_added(self, entity: Entity):
        pass

    def on_entity_removed(self, entity: Entity):
        pass


class World:
    """Контейнер entities/систем. O(1) lookup, быстрый query по компонентам."""
    def __init__(self):
        self._entities: Dict[str, Entity] = {}
        self._systems: List[System] = []
        self._comp_index: Dict[Type[Component], Set[str]] = defaultdict(set)

    def create_entity(self, entity_id: str = None) -> Entity:
        entity = Entity(entity_id)
        self._entities[entity.id] = entity
        return entity

    def add_entity(self, entity: Entity) -> Entity:
        self._entities[entity.id] = entity
        for comp_type in entity.component_types:
            self._comp_index[comp_type].add(entity.id)
        for system in self._systems:
            if entity.has(*system.required) and system.required:
                system.on_entity_added(entity)
        return entity

    def remove_entity(self, entity_id: str) -> Optional[Entity]:
        entity = self._entities.pop(entity_id, None)
        if entity:
            for comp_type in entity.component_types:
                self._comp_index[comp_type].discard(entity_id)
            for system in self._systems:
                if entity.has(*system.required) and system.required:
                    system.on_entity_removed(entity)
        return entity

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        return self._entities.get(entity_id)

    def add_component(self, entity_id: str, component: Component):
        entity = self._entities.get(entity_id)
        if entity:
            entity.add(component)
            self._comp_index[type(component)].add(entity_id)

    def query(self, *comp_types: Type[Component]) -> Iterator[Entity]:
        if not comp_types:
            yield from self._entities.values()
            return
        sets = [self._comp_index.get(ct, set()) for ct in comp_types]
        if not sets:
            return
        result_ids = sorted(sets, key=len)[0].copy()
        for s in sorted(sets, key=len)[1:]:
            result_ids &= s
            if not result_ids:
                return
        for eid in result_ids:
            entity = self._entities.get(eid)
            if entity and entity.has(*comp_types):
                yield entity

    def query_tag(self, tag: str) -> Iterator[Entity]:
        for entity in self._entities.values():
            if entity.has_tag(tag):
                yield entity

    def add_system(self, system: System):
        self._systems.append(system)
        self._systems.sort(key=lambda s: s.priority)

    def update(self, dt: float):
        for system in self._systems:
            matching = list(self.query(*system.required)) if system.required else list(self._entities.values())
            system.update(matching, dt)

    @property
    def entity_count(self) -> int:
        return len(self._entities)

    def clear(self):
        self._entities.clear()
        self._comp_index.clear()
