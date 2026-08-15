import numpy as np
from config.parameter_carrier import ParameterCarrier


class Divide:

    def __init__(self, cc: ParameterCarrier):
        self.cc = cc

    # divide parameter, output is array[x_divide_number, y_divide_number, x_increase, y_increase]
    def level1_divide_parameter(self, total_density, trajectory_number, border2):
        divide_threshold = getattr(self.cc, "level1_divide_threshold", 20)
        initial_parameter = getattr(self.cc, "level1_initial_parameter", 150.0)
        top = border2[0]
        bot = border2[1]
        lef = border2[2]
        rig = border2[3]
        para = 20
        assert(para)
        print(para)
        assert para > 1, 'need no dividing'
        if para > divide_threshold:
            para = divide_threshold
        x_divide_number = para
        y_divide_number = para
        x_divide_number = int(x_divide_number)
        y_divide_number = int(y_divide_number)
        x_increase = 1 / x_divide_number * (rig - lef)
        y_increase = 1 / y_divide_number * (top - bot)
        divide_parameter1 = np.array([x_divide_number, y_divide_number, x_increase, y_increase])
        print("1level=")
        print(divide_parameter1)
        return divide_parameter1

    def subdividing_parameter(self, noisy_density):
        initial_parameter = getattr(self.cc, "level2_initial_parameter", 50.0)
        divide_threshold = getattr(self.cc, "level2_divide_threshold", 3)
        subdivide_parameter1 = int(np.ceil(np.sqrt(noisy_density / initial_parameter)))
        divide_threshold = 3
        if subdivide_parameter1 > divide_threshold:
            subdivide_parameter1 = divide_threshold
        print("subdivide_parameter1=")
        print(subdivide_parameter1)
        return subdivide_parameter1




