from app.enrich.buckets import BucketClassifier


def test_bucket_classifier_matches_keywords(tmp_path):
    config = tmp_path / 'buckets.yaml'
    config.write_text(
        'buckets:\n  buying:\n    keywords:\n      - mortgage\n    handles: []\n'
    )
    classifier = BucketClassifier(config_path=config)
    bucket, scores = classifier.classify('The mortgage process was easy with Opendoor')
    assert bucket == 'buying'
    assert scores['buying'] > 0
