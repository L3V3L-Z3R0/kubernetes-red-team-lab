.PHONY: test policy terraform rollout verify

test:
	helm lint --strict charts/report-api
	python3 -m pytest -q service/tests tests

policy:
	kyverno test policy/ --require-tests --warnings-as-errors
	bash policy/check-chart.sh

terraform:
	terraform -chdir=infra/eks-logs fmt -check -recursive
	terraform -chdir=infra/eks-logs init -backend=false -input=false -lockfile=readonly
	terraform -chdir=infra/eks-logs validate
	terraform -chdir=infra/eks-logs test

rollout:
	bash scripts/rollout.sh

verify: test policy terraform
