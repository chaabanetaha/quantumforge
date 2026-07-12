from quantumforge.backends import akaikkr_backend, gpaw_backend, pyscf_backend, triqs_backend


def all_statuses():
    return [pyscf_backend.status(), gpaw_backend.status(), akaikkr_backend.status(), triqs_backend.status()]
