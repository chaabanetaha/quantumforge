# LinkedIn post - QuantumForge MnAs use case

**Can a student reproduce the results of a published paper - not as a black-box exercise, but in a way that helps them understand the physics and get their hands dirty?**

That question is one of the reasons we built **QuantumForge Laptop**.

For our new open-source use case, we studied hexagonal alpha-MnAs using the 2006 Physical Review B paper by Sandratskii and Sasioglu as a reference. The paper is a beautiful teaching case because it does more than report magnetic moments: it shows why a simple Heisenberg model has quantitative limits in MnAs, especially because the induced As moment changes with the Mn spin configuration.

In the QuantumForge workflow, a student can:

- build the NiAs-type P6_3/mmc structure;
- compare published and PAW-PBE magnetic moments;
- inspect spin-resolved DOS and Mn-3d/As-4p hybridization;
- run a coupled spin-structure Monte Carlo benchmark on a normal laptop;
- vary the random seed, lattice size, heating/cooling schedule, and model bias;
- see exactly which results are computed, archived, calibrated, or taken from literature.

Our benchmark obtained a Mn local moment of **3.4546 mu_B** versus **3.32 mu_B** in the paper, an As induced moment of **-0.1167 mu_B** versus **-0.10 mu_B**, and a calibrated phase-fraction crossing of **318.42 K** versus the paper's **313 K** transition.

But the most important result is not the closeness of those numbers. The transition model contains a calibrated structural bias, and its short-run hysteresis is too large. QuantumForge says that openly.

For us, reproducibility means more than "the code runs." It means the student can trace every assumption, challenge the model, understand uncertainty, and explain what the calculation does **not** prove.

That is how computational materials science becomes part of a student's journey rather than a screenshot at the end of it.

#QuantumForge #OpenScience #ComputationalPhysics #MaterialsScience #DFT #MonteCarlo #ReproducibleResearch #PhysicsEducation #OpenSource #MnAs
