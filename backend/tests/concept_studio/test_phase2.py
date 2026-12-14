import pytest

from app.concept_studio.simulations.address import page_fault, tlb_lookup
from app.concept_studio.simulations.blocks import dma, read_block, ssd_versus_ram
from app.concept_studio.simulations.cores import two_cores
from app.concept_studio.simulations.cycle import alu, branch, interrupt, pipeline, syscall
from app.concept_studio.simulations.hierarchy import cache_access, probe

pytestmark = pytest.mark.pure


def test_page_fault_loads_the_free_frame():
    hit = page_fault(3)
    assert hit["fault"] is False
    assert hit["frame"] == 7
    miss = page_fault(5)
    assert miss["fault"] is True
    assert miss["frame"] == 5
    assert miss["disk_block"] == 5


def test_tlb_hit_skips_the_walk():
    hit = tlb_lookup(3, False)
    assert hit["hit"] is True
    assert hit["walked"] is False
    miss = tlb_lookup(3, True)
    assert miss["hit"] is False
    assert miss["walked"] is True
    assert miss["frame"] == 7
    invalid = tlb_lookup(4, True)
    assert invalid["fault"] is True


def test_file_map_is_not_contiguous():
    assert read_block(1)["block"] == 5
    assert read_block(3)["fault"] is True


def test_dma_does_not_copy_each_byte_in_the_cpu():
    moved = dma(128)
    assert moved["chunks"] == 2
    assert moved["cpu_ops"] == 2
    assert moved["programmed_ops"] == 128


def test_ssd_costs_more_than_ram():
    assert ssd_versus_ram(True) == {"where": "ram", "cost": 100, "ssd": False}
    assert ssd_versus_ram(False)["cost"] == 100000


def test_cache_and_hierarchy():
    assert cache_access(0x1000)["hit"] is True
    miss = cache_access(0x2000)
    assert miss["hit"] is False
    assert miss["filled"] is True
    fallen = probe("ssd")
    assert fallen["visited"] == ["register", "l1", "ram", "ssd"]
    assert fallen["cost"] == 100000


def test_cycle_family():
    assert alu(2, 3)["result"] == 5
    assert pipeline(4, False)["stages"] == ["D", "C", "B", "A"]
    assert pipeline(4, True)["stages"] == ["C", "B", None, "A"]
    assert branch(True)["flushed"] == ["TAKEN"]
    assert interrupt(True)["saved"] == 2
    assert syscall("write")["result"] == "4 bytes stored"


def test_two_cores_stay_stale_until_they_coordinate():
    stale = two_cores("A", False)
    assert stale["A"] == 9
    assert stale["B"] == 1
    assert stale["stale"] is True
    fresh = two_cores("A", True)
    assert fresh["A"] == fresh["B"] == fresh["memory"] == 9
    assert fresh["stale"] is False
