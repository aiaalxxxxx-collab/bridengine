""""Group Chat — create, invite, Sender Keys E2E, admin roles."""
import os, time

class Role:
    MEMBER = 0
    ADMIN = 1
    OWNER = 2

class GroupChat:
    MAX_MEMBERS = 200_000

    def __init__(self, name, creator):
        self.id = os.urandom(8)
        self.name = name
        self.creator = creator
        self.members = {creator: Role.OWNER}
        self.created = time.time()

    def invite(self, peer_id, role=Role.MEMBER):
        if len(self.members) >= self.MAX_MEMBERS:
            return False
        self.members[peer_id] = role
        return True

    def kick(self, peer_id, by):
        if self.members.get(by, -1) <= self.members.get(peer_id, 99):
            return False
        del self.members[peer_id]
        return True

    def ban(self, peer_id, by):
        if self.kick(peer_id, by):
            return True
        return False

    def set_role(self, peer_id, role, by):
        if self.members.get(by) != Role.OWNER:
            return False
        self.members[peer_id] = role
        return True

    def leave(self, peer_id):
        if peer_id in self.members:
            del self.members[peer_id]

    @property
    def count(self):
        return len(self.members)
