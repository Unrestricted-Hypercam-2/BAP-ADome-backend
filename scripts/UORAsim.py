import numpy as np
import csv

def simulate_uora(N=100, R=9, EOCW_min=4, EOCW_max=8, seed=None):
	"""
	simple Uplink OFDMA-based Random Access channel access mechanism simulation.
	representative of the expected network structure used in the project.
	N = amount of nodes in the network
	R = available Resource Units
	EOCW_min = value used in determining the initial collision window
	EOCW_max = value determining the maximum collision window
	"""

	rng = np.random.default_rng(seed)
	OCW_min = (2**EOCW_min) - 1
	OCW_max = (2**EOCW_max) - 1

	# Each node has a backoff stage and OBO counter
	nodes = []

	for _ in range(N):
		obo = rng.integers(0, OCW_min + 1)
		nodes.append([0, obo])

	rounds = 0
	total_success = 0
	total_collisions = 0

	while nodes:
		rounds += 1
		ru_users = [[] for _ in range(R)]

		# UORA eligibility and OBO countdown
		for i, (stage, obo) in enumerate(nodes):

			if obo < R:
				ru = rng.integers(0, R)
				ru_users[ru].append(i)

			else:
				nodes[i][1] -= R

		successful = set()
		collided = set()

		# Resolve RU conflicts
		for users in ru_users:

			if len(users) == 1:
				successful.add(users[0])

			elif len(users) > 1:
				collided.update(users)

		# Update collision stages and OBO
		for i in collided:

			stage, obo = nodes[i]

			stage = min(stage + 1, 4)

			ocw = min(
				(OCW_min + 1) * (2 ** stage) - 1,
				OCW_max
			)

			nodes[i] = [
				stage,
				rng.integers(0, ocw + 1)
			]

		# Remove successful nodes
		nodes = [
			node for i, node in enumerate(nodes)
			if i not in successful
		]

		total_success += len(successful)
		total_collisions += len(collided)

	return {
		"rounds": rounds,
		"successful_packets": total_success,
		"collided_transmissions": total_collisions
	}


runs = 1000  # amount of trials per EOCW value per node amount

# node sweep parameters, controls various range(nodes_min, nodes_max, node_step) functions
nodes_min =
nodes_max =
node_step = 1

# EOCW parameters, controls various ranges. Too small or large values of EOCW_max may lead to the simulation stalling due to the conflict resolution approaching being statistically impossible.
EOCW_min_min =
EOCW_min_max =
EOCW_max_offset_min =
EOCW_max_offset_max = 

result_array = np.zeros((len(range(nodes_min, nodes_max, node_step)), runs))
for j in range(EOCW_min_min, EOCW_min_max):
	for h in range(j+EOCW_max_offset_min, j+EOCW_max_offset_max):
		n = 0
		for i in range(nodes_min, nodes_max, node_step):
			# simulate trials equal to runs value, with a deterministic seed
			results = [simulate_uora(N=i, EOCW_min=j, EOCW_max=h, seed=k+(runs*j)+(runs*runs*h)) for k in range(runs)]
			result_array[n, :] = [x["rounds"] for x in results]
			print(i, j, h, ((2**j) - 1), np.mean(result_array[n]), np.std(result_array[n]), np.mean([x["collided_transmissions"] for x in results]))
			n += 1
		# output every measurement step to a separate file as a simple way to ensure progress is saved if the process is interrupted
		with open(f"UORAsim_EOCW_min{j}_EOCW_max{h}_RUNS{runs}_len{len(range(nodes_min, nodes_max, node_step))}_max{max(range(nodes_min, nodes_max, node_step))}", "w", newline='') as csvfile:
			writer = csv.writer(csvfile)
			writer.writerows(result_array)















