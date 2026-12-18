# PayLink deployment comparison

## Scope and assumptions

PayLink runs the FastAPI app, PostgreSQL, RabbitMQ, a payment worker, notification and reconciliation workers, and three mock billers (ElectroCo, AquaCo and TopUpNet). Docker Compose starts these together on the team laptop. The cloud options below are proposed deployments and have not been run or load-tested.

Prices are illustrative USD On-Demand rates for US East (N. Virginia), us-east-1, checked 18 December 2026. Assume Linux x86, 730 hours per month, continuous operation and no discounts or free-tier credits. Prices can change. The estimates cover the specified resources only and exclude taxes, data transfer, public IPv4, load balancing, logs, extra CPU credits and managed data services.

## Monthly estimates

| Option | Calculation | Estimated monthly cost |
|---|---|---|
| Local Compose | Existing laptop. Incremental electricity = average kW x 730 x local electricity rate | No new cloud charge; electricity and internet still apply |
| EC2 VM | t3.medium at $0.0418/hour x 730 = $30.51; 30 GiB gp3 at $0.08/GiB-month = $2.40 | Approximately $32.91 for compute and disk |
| ECS Fargate | 3 tasks x 730 x [(0.5 vCPU x $0.04048/vCPU-hour) + (1 GB x $0.004445/GB-hour)] | Approximately $54.06 for task compute and memory |

EC2 Linux usage is metered per second with a minimum of 60 seconds, while rates are commonly quoted per hour. The EC2 example assumes the complete demo stack fits on one VM. The Fargate example models only three tasks for the API, notifications and reconciliation. It excludes the payment worker, mock billers, RabbitMQ and PostgreSQL, which require additional capacity. At the same task size, each extra continuously running task adds approximately $18.02/month. Neither figure is a complete production quote.

Both cloud options can use Amazon RDS for PostgreSQL. Add the selected RDS instance, storage, backup retention and any Multi-AZ costs to the estimate. A Fargate deployment also needs a broker such as a separately hosted RabbitMQ instance or a managed compatible service. Size these resources and networking before quoting a total. The official AWS calculator can price the selected region and topology.

## Fit and operational trade-offs

| Criterion | Local Compose | EC2 VM | ECS Fargate |
|---|---|---|---|
| Scaling | Limited by laptop CPU, RAM and disk | Resize the VM or split services across hosts | Scale API and workers independently; size database and broker separately |
| Availability | Laptop and power are single points of failure | One VM is a single point of failure | Multiple tasks can reduce application outages; shared data services remain critical |
| Fit | Course demo and local deployment | Small pilot with team-managed host | Independent worker scaling and managed container scheduling |
| Deployment effort / CI/CD | Existing GitHub Actions self-hosted runner rebuilds Compose, checks /health and provides a rollback workflow | A proposed runner deployment would build images, deploy to the VM, check /health and restore the last good image or commit if needed | A proposed workflow would build images, update ECS task definitions and services, check service health and restore a previous task revision if needed |
| Database | PostgreSQL volume on the laptop; keep independent backups | PostgreSQL on the VM for a demo or RDS for managed backups and recovery | RDS for PostgreSQL is a suitable managed option; plan restore testing and availability |

## Performance and financial recovery

The brief targets 100 payments/second for 60 seconds. The current laptop has not been shown to sustain that load. Test with the actual Compose stack and mock billers, recording throughput, latency, errors and resource use. The t3.medium is a burstable example and its CPU baseline can limit sustained work. The Fargate task sizes are a cost illustration and require load testing before sizing is accepted.

The ledger is the source of wallet balances. A lost or inconsistent database can affect financial history. For a deployed system, schedule backups, define recovery point and recovery time targets, and test restoration in a separate environment. RDS can provide automated backups and point-in-time recovery, subject to configured retention. Verify ledger and audit consistency after a restore. Application rollback does not reverse database migrations or external biller payments.

## Decision

Keep the current Compose deployment for the coursework. Its pipeline uses the team runner and a health check, with rollback documented in [deployment.md](deployment.md). For a pilot, compare a VM with RDS against the cost and effort of operating PostgreSQL on the VM. For variable demand, evaluate Fargate with RDS and a broker after measuring resource needs. Cloud deployment and rollback remain proposals until implemented and tested.

## Official pricing references

- [EC2 T3 Linux pricing and CPU baseline](https://aws.amazon.com/ec2/instance-types/t3/)
- [EBS pricing](https://aws.amazon.com/ebs/pricing/)
- [Fargate pricing](https://aws.amazon.com/fargate/pricing/)
- [AWS worked example with Fargate unit rates](https://docs.aws.amazon.com/solutions/latest/prebid-server-deployment-on-aws/cost1.html)
- [RDS for PostgreSQL pricing](https://aws.amazon.com/rds/postgresql/pricing/)
- [AWS Pricing Calculator](https://calculator.aws/)
