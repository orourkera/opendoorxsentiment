from app.ingest.queries import build_bucket_query


def test_build_bucket_query_includes_base_brand():
    query = build_bucket_query('buying', {'keywords': ['mortgage'], 'handles': []})
    assert 'Opendoor' in query.query
    assert 'mortgage' in query.query
