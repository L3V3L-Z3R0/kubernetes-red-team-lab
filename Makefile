HELLO = gitops/apps/hello-kubeadm
VALUES = gitops/environments/team-lab
EKS = infrastructure/terraform/eks

.PHONY: test falco terraform rollout
test:
	helm lint --strict $(HELLO)
	helm lint --strict $(HELLO) -f $(VALUES)/hello-kubeadm-values.yaml
	python -m pytest -q tests

falco:
	bash scripts/render-falco.sh

terraform:
	terraform -chdir=$(EKS) fmt -check -recursive
	terraform -chdir=$(EKS) init -backend=false -input=false -lockfile=readonly
	terraform -chdir=$(EKS) validate
	terraform -chdir=$(EKS) test

rollout:
	bash scripts/rollout.sh
