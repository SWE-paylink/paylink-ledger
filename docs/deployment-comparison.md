# Deployment comparison

## Scope
The current deployment runs on a team laptop with Docker Compose. Compare it with a single EC2 VM and Amazon ECS on Fargate. Cloud options are proposals and have not been deployed or benchmarked for this project.

| Criterion | Local Compose | EC2 VM | ECS Fargate |
|---|---|---|---|
| Cost | Existing laptop, electricity and internet; no new cloud bill | Hourly VM, disk, data transfer and optional managed services | Requested vCPU, memory and storage duration, plus networking, logs and data services |
| Scaling | Limited by laptop resources | Resize VM or add instances and manage orchestration | Scale tasks independently; database and broker capacity still matter |
| Operational risk | Laptop must stay on; one host failure stops the stack | One VM remains a failure point unless redundancy is added; team maintains OS | Less host maintenance; more infrastructure and service configuration |
| Fit | Coursework demo and local deployment | Straightforward lift of Compose for a small pilot | Useful for independently scaling API and workers |

## Cost basis
No measured cloud bill is available. For a 730-hour month, estimate EC2 compute as 730 times the selected hourly instance rate, then add storage and transfer. For Fargate sum task vCPU-hours and GB-hours at regional rates, then add logs, networking, database and broker costs. Region, task sizing and availability requirements must be selected before quoting a total. Use the official pricing calculators for a current estimate.

## Decision
Keep Compose for the course because the brief requires a local deployment and the team already uses it. For a pilot, evaluate a VM with backups and an explicit recovery plan. For variable production traffic, evaluate Fargate with separately managed data services after measuring load. Neither cloud option automatically makes the database highly available.

## Sources
- [AWS EC2 pricing](https://aws.amazon.com/ec2/pricing/on-demand/)
- [AWS Fargate pricing](https://aws.amazon.com/fargate/pricing/)
- [AWS ECS pricing](https://aws.amazon.com/ecs/pricing/)
