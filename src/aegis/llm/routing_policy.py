from enum import Enum


class RoutingStrategy(str, Enum):

    PRIORITY = "priority"

    LOWEST_COST = "lowest_cost"

    LOWEST_LATENCY = "lowest_latency"