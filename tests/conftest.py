import pytest


class FakeCard:
    def __init__(self, lst, name, desc="", due=None):
        self.id = f"c{id(self)}"
        self.name, self.desc, self.due, self.closed, self._list = name, desc, due, False, lst
        self.url = "https://trello.test/c"

    def change_list(self, list_id):
        self._list.board.move(self, list_id)

    def set_closed(self, closed):
        self.closed = closed
        self._list.cards.remove(self)


class FakeList:
    def __init__(self, board, name):
        self.board, self.name, self.id, self.cards = board, name, f"l-{name}", []

    def add_card(self, name, desc="", due=""):
        card = FakeCard(self, name, desc, due or None)
        self.cards.append(card)
        return card

    def list_cards(self):
        return list(self.cards)


class FakeBoard:
    def __init__(self, name, lists):
        self.name, self.closed, self.url = name, False, "https://trello.test/b"
        self._lists = [FakeList(self, n) for n in lists]

    def list_lists(self):
        return list(self._lists)

    def move(self, card, list_id):
        card._list.cards.remove(card)
        dest = next(l for l in self._lists if l.id == list_id)
        dest.cards.append(card)
        card._list = dest


class FakeClient:
    def __init__(self, boards):
        self._boards = boards

    def list_boards(self):
        return self._boards


@pytest.fixture
def board():
    return FakeBoard("DIO", ["A fazer", "Em andamento", "Concluído"])


@pytest.fixture
def fake_trello(monkeypatch, board):
    from pulseboard import trello_service

    client = FakeClient([board])
    orig = trello_service.TrelloService.__init__

    def init(self, c=None):
        monkeypatch.setenv("TRELLO_API_KEY", "k")
        monkeypatch.setenv("TRELLO_TOKEN", "t")
        orig(self, client)

    monkeypatch.setattr(trello_service.TrelloService, "__init__", init)
    return board
