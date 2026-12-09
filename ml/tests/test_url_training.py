from ml.src.training.url_model import split_domain_indices


def test_domain_split_keeps_groups_disjoint():
    labels = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]
    domains = ["a.example", "a.example", "b.example", "b.example", "c.example", "c.example", "d.example", "d.example", "e.example", "e.example"]

    train, validation, test = split_domain_indices(labels, domains)

    train_domains = {domains[i] for i in train}
    validation_domains = {domains[i] for i in validation}
    test_domains = {domains[i] for i in test}
    assert train_domains.isdisjoint(validation_domains)
    assert train_domains.isdisjoint(test_domains)
    assert validation_domains.isdisjoint(test_domains)
