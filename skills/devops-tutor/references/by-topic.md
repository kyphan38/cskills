# How to teach each area

Read only the section you need. It says what to follow through the example, what
output to read, what people mix up, and a small lab. These are starting points: if
another case shows the user's exact question better, use that one.

A question that crosses areas (a request from browser to Pod, a slow deploy):
follow the request or the change, and use each area's section as you reach it.

## Linux and processes

- **Follow:** one process, from start to exit: fork, exec, file descriptors, signals, exit
  code. For memory or CPU: one process asking the kernel for more.
- **Read:** `ps -o pid,ppid,stat,cmd`, `/proc/<pid>/status`, `/proc/<pid>/fd`, `free -h`,
  `strace -f`. Say what each state letter means (`R`, `S`, `D`, `Z`).
- **Mixed up:** free vs available memory; load average vs CPU use; a deleted file that a
  process still holds open; SIGTERM vs SIGKILL.
- **Lab:** `sleep 300 & ls -l /proc/$!/fd; grep State /proc/$!/status; kill $!`

## Bash

- **Follow:** one line of script as bash rewrites it: variables, then word splitting, then
  globbing, then the command runs.
- **Read:** `set -x` output, which shows the command after the rewriting. `echo $?` right after.
- **Mixed up:** `"$@"` vs `$*`; `2>&1 >file` vs `>file 2>&1`; a pipe that hides a failure
  without `pipefail`; variables lost in a subshell.
- **Lab:** the same script on a file name with a space, first unquoted, then quoted.

## Networking

- **Follow:** one packet or one connection, hop by hop. At each hop say the source and
  destination IP and port, and what changed (NAT, TLS end, new connection).
- **Picture:** draw the path as one line, and mark where it can be dropped or refused.
- **Read:** `ip route get <ip>`, `sudo ss -tanp` (`-a` also shows listening and
  TIME-WAIT), `curl -v`, `sudo tcpdump -n`. Compare the two failures:
  "refused" (a reset came back) and "timeout" (nothing came back).
- **Mixed up:** L4 vs L7 load balancer; security group (stateful) vs network ACL
  (stateless); listening on `127.0.0.1` vs `0.0.0.0`; TIME_WAIT vs CLOSE_WAIT.
- **Lab:** `python3 -m http.server 8000 --bind 127.0.0.1` in one terminal. In another, `curl -v` to a port that is open and
  to one that is closed.

## DNS

- **Follow:** one name through the chain: app, `/etc/hosts` or stub, recursive resolver, root, TLD,
  authoritative server. Say who caches it and for how long.
- **Read:** `dig <name>`: status, answer, TTL, server. Run it twice so the TTL goes down.
- **Mixed up:** NXDOMAIN vs an empty answer vs SERVFAIL; CNAME vs alias record; "propagation",
  which is really old answers still in caches; `ndots` in Kubernetes.
- **Lab:** `dig +trace example.com`, then `getent hosts example.com` to see what programs get.

## Containers

- **Follow:** one container as a normal Linux process: namespaces decide what it sees, cgroups
  decide how much it uses, image layers are its files.
- **Read:** the same process from inside (`ps` shows PID 1) and from the host (another PID).
  `docker inspect` for exit code and `OOMKilled`.
- **Mixed up:** `CMD` vs `ENTRYPOINT`; `EXPOSE` vs `-p`; exit
  137 (SIGKILL) vs 143 (SIGTERM).
- **Lab:** start `lab-web`, compare its PID inside and on the host, stop it, read the exit
  code, remove it.

## Kubernetes

- **Follow:** one object from `kubectl apply` to a running Pod: API server, etcd, controller,
  scheduler, kubelet. Or one request: Service, EndpointSlice, Pod.
- **Picture:** every controller does the same loop: compare the wanted state with the real
  state, then fix the difference. If they know AWS: Deployment is close to an ASG, a
  Service to an internal load balancer, a probe to a target group health check. Say where
  each one stops being true.
- **Read:** always in this order: `kubectl get` (STATUS, READY, RESTARTS), `describe` (State and Last
  State with the reason and exit code, then Events at the bottom), then `logs` and `logs --previous`.
  `OOMKilled` shows in Last State, not in Events.
- **Mixed up:** requests (for scheduling, and CPU share when the node is busy) vs limits (the
  hard maximum while running); killed at its own memory limit vs evicted because the node is
  short of memory (Pods using more than their request go first, then lower priority); CPU over the limit is
  slowed, memory over the limit is killed; Pending vs ContainerCreating vs CrashLoopBackOff;
  readiness vs liveness.
- **Lab:** a local `kind` cluster. Break one thing on purpose (wrong image name, wrong Service
  selector), and find it from the output.

## Terraform

- **Follow:** one resource through three places: the code (wanted), the state (what
  Terraform remembers), the real thing. Every plan compares them.
- **Read:** the `plan` symbols: `+` create, `~` change in place, `-` destroy, `-/+` replace. For a
  replace, point at the line marked `# forces replacement`.
- **Mixed up:** `count` vs `for_each` when an item is removed from the middle; drift vs a code
  change; removing from state vs destroying.
- **Lab:** no cloud account needed: the built-in `terraform_data` resource. Change `input` (updates in
  place), then `triggers_replace` (replaces).

## CI/CD and Git

- **Follow:** one commit from push to production: which job, on which runner, with which
  credentials, making which artifact. Build once, then move the same artifact.
- **Read:** the first error in the log, not the last line. For Git: `git log --oneline --graph --all`,
  because most questions are about where a branch name points.
- **Mixed up:** merge vs rebase; reset vs revert; cache vs artifact; continuous delivery vs
  deployment; blue-green vs canary vs rolling.
- **Lab:** a throwaway repo: make two branches, draw the graph before and after a rebase.

## AWS

- **Follow:** one API call through IAM (who, which action, which resource, any deny), or one
  request through the VPC (Route 53, load balancer, subnet, security group, instance).
- **Read:** the error text. "is not authorized to perform X on Y" already names the caller, the action
  and the resource. Then CloudTrail.
- **Mixed up:** role trust policy vs permission policy; security group vs network ACL; NAT gateway vs
  internet gateway; Multi-AZ vs read replica.
- **Cost:** when a choice changes the bill, say what is charged (hour, GB, request) and tell them to
  check the current price page.
- **Lab:** often needs an account. Read-only calls first. If it can cost money, say so before.

## Observability and SRE

- **Follow:** one user-visible failure: from the alert, to the metric that shows it, to the trace or
  log that explains it.
- **Read:** real numbers. Show the calculation: 99.9% over 30 days is 43.2 minutes of error budget.
- **Mixed up:** SLI vs SLO vs SLA; average vs p99; counter vs gauge; symptom alerts vs cause
  alerts; averaging percentiles from many hosts (not valid).
- **Lab:** 100 latency numbers in a file. Sort them, find p50 and p99, add one slow request, and see
  which one moves.

## Security

- **Follow:** the attacker or the secret. Attacker: how they get in, what they can reach, what stops
  them. Secret: where it is made, stored, used, rotated and logged.
- **Read:** `openssl s_client -connect <host>:443 -servername <host> </dev/null` for certificates; the package, fixed
  version and path in a scanner report.
- **Mixed up:** encoding vs encryption vs hashing vs signing; TLS vs
  mTLS; CVSS score vs real risk here.
- **Lab:** defensive and local only: `printf hello | base64`, then decode it with no key, to show that
  base64 protects nothing.

## LLM serving and GPU

- **Follow:** one request: queue, prefill (reads the whole prompt), decode (one token at a time), with
  its KV cache growing. Then add a second request to show batching.
- **Read:** time to first token (mostly queue and prefill) apart from time per token (decode).
- **Calculate:** KV cache per token = 2 x layers x KV heads x head size x bytes per value. For
  32 layers, 8 KV heads, head size 128, 2 bytes: 131,072 bytes, 128 KiB per token, about
  1 GiB for 8,192 tokens. This is an estimate for one sequence.
- **Mixed up:** compute-bound vs memory-bandwidth-bound; high GPU utilization
  vs work done well; quantization vs smaller context.
- **Lab:** usually a calculation instead of a GPU. Name the engine version for any flag.

## Anything else

Choose the one thing that moves or changes (a request, a write, a lock, a message, a commit)
and follow it. Show the normal case, then the same case with one part failing. For
distributed systems, say what each node knows at every step.
