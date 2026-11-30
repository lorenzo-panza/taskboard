import pytest


def test_create_task(client):
    r = client.post('/tasks', json={'title': 'Write report'})
    assert r.status_code == 201
    assert r.json()['id'] == 1
    assert r.json()['title'] == 'Write report'
    assert r.json()['status'] == 'todo'


@pytest.mark.parametrize('payload', [{'title': ' '}, {'title': 'Test', 'status': 'invalid'}, {'title': 'Test', 'id': 999}, {'title': None}, {'title': 'x'*201}, {'title': 'Test', 'description': 'x'*2001}, {'title': 'Test', 'status': None}, {}])
def test_invalid_create(client, payload):
    assert client.post('/tasks', json=payload).status_code == 422


@pytest.mark.parametrize('method', ['GET', 'PATCH', 'DELETE'])
def test_unknown_id(client, method):
    kwargs = {'json': {'status': 'done'}} if method == 'PATCH' else {}
    assert client.request(method, '/tasks/999', **kwargs).status_code == 404


@pytest.mark.parametrize('method', ['GET', 'PATCH', 'DELETE'])
def test_invalid_id(client, method):
    kwargs = {'json': {'status': 'done'}} if method == 'PATCH' else {}
    assert client.request(method, '/tasks/0', **kwargs).status_code == 422


def test_partial_update(client):
    client.post('/tasks', json={'title': 'Test'})
    r = client.patch('/tasks/1', json={'status': 'done'})
    assert r.status_code == 200
    assert r.json()['title'] == 'Test'
    assert r.json()['status'] == 'done'


@pytest.mark.parametrize('field', ['title', 'status'])
def test_null_update(client, field):
    client.post('/tasks', json={'title': 'Test'})
    assert client.patch('/tasks/1', json={field: None}).status_code == 422


def test_delete(client):
    client.post('/tasks', json={'title': 'Test'})
    assert client.delete('/tasks/1').status_code == 204
    assert client.get('/tasks/1').status_code == 404


def test_trim_title(client):
    r = client.post('/tasks', json={'title': '  Test  '})
    assert r.status_code == 201
    assert r.json()['title'] == 'Test'

def test_unknown_field_update(client):
    client.post("/tasks", json={"title": "Test"})
    response = client.patch("/tasks/1", json={"id": 999})
    assert response.status_code == 422