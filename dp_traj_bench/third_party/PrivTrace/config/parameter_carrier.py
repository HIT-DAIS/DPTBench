class ParameterCarrier:

    def __init__(self, args):
        self.dataset_file_name = args['dataset_file_name']
        self.total_epsilon = args['total_epsilon']
        self.epsilon_partition = args['epsilon_partition']
        self.trajectory_number_to_generate = args['trajectory_number_to_generate']
        # 一级网格：每格期望点数 & 每维最大划分数
        self.level1_initial_parameter = args.get('level1_initial_parameter', 1400)  # 默认 150
        self.level1_divide_threshold  = args.get('level1_divide_threshold', 6)      # 默认 20

        # 二级细分：每格期望点数 & 每维最大细分数
        self.level2_initial_parameter = args.get('level2_initial_parameter', 700)  # 默认 50
        self.level2_divide_threshold  = args.get('level2_divide_threshold', 3)      # 默认 3
        print("[ParameterCarrier] L1_init=", self.level1_initial_parameter,
              " L1_thresh=", self.level1_divide_threshold,
              " L2_init=", self.level2_initial_parameter,
              " L2_thresh=", self.level2_divide_threshold,
              flush=True)

