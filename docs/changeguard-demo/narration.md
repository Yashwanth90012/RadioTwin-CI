# RadioTwin CI · ChangeGuard

Built by Yashwanth Puligilla. English synthetic narration rendered locally with Kokoro. Timings are elapsed program time.

**00:00**　A radio goes quiet. For a few seconds, it looks like a good decision.

**00:06**　Then traffic jumps. Ten people need service, and the radio is still waking up.

**00:12**　In an autonomous RAN, a policy can cut modeled energy while users lose throughput.

**00:18**　Before rollout, can we find that failure, reproduce it, and explain exactly who was affected?

**00:25**　This is RadioTwin CI, ChangeGuard. An independent research prototype by Yashwanth Puligilla.

**00:32**　Sionna RT maps the district. We test both policies on identical traffic.

**00:38**　We search for regressions and replay the evidence. Measured telemetry provides a separate check.

**00:45**　Here’s Prism District in the live Chromium console. The buildings and three transmitters are synthetic.

**00:51**　The moving marker is a coverage scan. For the multi-user run, we switch to street paths.

**00:58**　I’ll compare always-on service with guarded sleep, using traffic seed 401.

**01:04**　Let’s add a six-second burst. Each of ten users requests ten extra megabits per second.

**01:11**　This starts a fresh CPU run. We trace the map, check the paths, then run both policies.

**01:18**　The replay check matches. Now follow tower two as the traffic changes.

**01:23**　At second twenty, the radio sleeps. Three seconds later it starts waking up.

**01:29**　Demand reaches 103 megabits per second. The candidate delivers just over fifteen.

**01:35**　Now compare the full forty-eight seconds. Even the baseline struggles with that burst.

**01:41**　It serves 54.44 percent of demand. Guarded sleep serves 47.72 percent.

**01:48**　That’s about fifty-five additional megabits of rejected traffic. What did the policy save?

**01:55**　Modeled energy falls from 4.53 to 4.36 watt-hours. That’s a simulation result.

**02:02**　Fifth-percentile throughput stays at half a megabit per second. Handovers rise from fourteen to seventeen.

**02:10**　Low SINR rises from one to eight user-seconds. Two more user-seconds have no estimate.

**02:17**　Those are counted separately. Service interruptions also rise, but remain within their limit.

**02:23**　Three checks fail. The served-demand loss alone exceeds the two-percentage-point allowance. Reject.

**02:30**　Can we discover a failure automatically? Here’s a separate challenge with an engineered quiet window.

**02:36**　Both searches get sixteen paired evaluations per trial. The guided search extends promising idle gaps.

**02:43**　On this seed, guided search hits the service limit on attempt six. Random search misses.

**02:50**　Across this frozen family, guided found failures in all twenty-four trials. Random found eleven.

**02:57**　That advantage depends on the scenario. Now remove arrivals while preserving the same violation.

**03:03**　Five events shrink to one. User two loses service during wake-up. The timeline shows when.

**03:10**　Download the incident and keep its checksum separately for independent replay.

**03:15**　Next, real observations. These commercial counters come from an anonymized radio network.

**03:21**　We count each shared radio once, and the baseband once, per fifteen-minute interval.

**03:27**　Here’s equipment energy against traffic volume. We can estimate consumption at a given load.

**03:33**　That cannot tell us how the network would respond to our sleep policy.

**03:39**　These O-RAN records let us predict the next reported SINR index from earlier measurements.

**03:45**　On the three later captures, linear regression slightly beats both persistence and boosting on average error.

**03:52**　Uncertainty matters too. A narrow band that works at familiar stations can miss badly at new ones.

**04:00**　The audit distinguishes three outcomes. An identical policy passes this single control.

**04:05**　A reproducible service breach is rejected. Changed evidence produces a different outcome.

**04:11**　The digest no longer matches. The system withholds a decision rather than trusting the numbers.

**04:17**　At unfamiliar stations, the pooled band covers only sixty-nine percent. Even doubling its width leaves one station below target.

**04:26**　Without local calibration, we withhold transfer. A measurement fit cannot approve a policy.

**04:32**　The AODT adapter validates configurations. Worker and GPU simulation remain unverified.

**04:40**　RadioTwin CI brings simulation, measurements and reproducible failure evidence together for offline review.

**04:47**　The next step is authorized operator lab validation, before any live network change.
