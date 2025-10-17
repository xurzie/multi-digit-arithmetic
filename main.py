import time

class BigInteger:
    def __init__(self, value=0):
        if isinstance(value, str):
            self.array = self.from_hex(value)
        elif isinstance(value, list):
            self.array = value
        elif isinstance(value, int):
            if value == 0:
                self.array = [0] * (1024 // 32)
            else:
                self.array = [value] + [0] * ((1024 // 32) - 1)
        else:
            self.array = [0] * (1024 // 32)

    @staticmethod
    def from_hex(hex_string):
        hex_string = hex_string.upper()
        n = 1024 // 32
        array = [0] * n
        bytes_per_element = 8
        hex_string = hex_string.zfill(n * bytes_per_element)
        for i in range(n):
            start = len(hex_string) - (i + 1) * bytes_per_element
            end = start + bytes_per_element
            array[i] = int(hex_string[start:end], 16)
        return array

    def __str__(self):
        return ''.join(f'{x:08x}' for x in reversed(self.array)).lstrip('0') or '0'

    def bit_length(self):
        num = len(self.array) - 1
        while num >= 0 and self.array[num] == 0:
            num -= 1
        if num == -1:
            return 0
        bit_length = num * 32
        temp = self.array[num]
        while temp != 0:
            temp >>= 1
            bit_length += 1
        return bit_length

    def length(self):
        old_len = 32
        while self.array[old_len - 1] == 0:
            old_len -= 1
            if old_len == 0:
                break
        return old_len

    def __add__(self, other):
        max_len = max(len(self.array), len(other.array))
        result = [0] * max_len
        carry = 0
        for i in range(max_len):
            a = self.array[i] if i < len(self.array) else 0
            b = other.array[i] if i < len(other.array) else 0
            total = a + b + carry
            result[i] = total & 0xFFFFFFFF
            carry = total >> 32
        if carry:
            result.append(carry)
        return BigInteger(result)

    def __sub__(self, other):
        max_len = max(len(self.array), len(other.array))
        result = [0] * max_len
        borrow = 0
        for i in range(max_len):
            a = self.array[i] if i < len(self.array) else 0
            b = other.array[i] if i < len(other.array) else 0
            total = a - b - borrow
            if total < 0:
                total += 0x100000000
                borrow = 1
            else:
                borrow = 0
            result[i] = total
        return BigInteger(result)

    def __eq__(self, other):
        return self.array == other.array

    def __ne__(self, other):
        return not self == other

    def __ge__(self, other):
        return self.compare(other) >= 0

    def __gt__(self, other):
        if isinstance(other, int):
            return self.compare(BigInteger([other])) > 0
        elif isinstance(other, BigInteger):
            return self.compare(other) > 0
        else:
            return NotImplemented

    def __lt__(self, other):
        return self.compare(other) < 0

    def to_binary_array(self):
        binary_string = ""
        for num in self.array:
            binary_string += bin(num)[2:]
        return binary_string

    def compare(self, other):
        max_index = max(len(self.array), len(other.array)) - 1
        extended_self = self.array + (max_index + 1 - len(self.array)) * [0]
        extended_other = other.array + (max_index + 1 - len(other.array)) * [0]
        for i in range(max_index, -1, -1):
            if extended_self[i] > extended_other[i]:
                return 1
            elif extended_self[i] < extended_other[i]:
                return -1
        return 0

    def long_mul_one_digit(self, b):
        n = len(self.array)
        result = [0] * (n + 1)
        carry = 0
        for i in range(n):
            temp = self.array[i] * b + carry
            result[i] = temp & 0xFFFFFFFF
            carry = temp >> 32
        result[n] = carry
        return result

    def long_mul(self, other):
        n = len(self.array)
        m = len(other.array)
        max_len = max(n, m)
        result = [0] * (n + m)

        a_extended = [0] * (max_len - n) + self.array
        b_extended = [0] * (max_len - m) + other.array

        for i in range(max_len):
            temp = self.long_mul_one_digit(b_extended[i])
            for j in range(len(temp)):
                if i + j < len(result):
                    result[i + j] += temp[j]

        carry = 0
        for i in range(len(result)):
            total = result[i] + carry
            result[i] = total & 0xFFFFFFFF
            carry = total >> 32
        if carry:
            result.append(carry)
        return BigInteger(result)

    def karatsuba_mul(self, other):
        if len(self.array) == 1 or len(other.array) == 1:
            return self.long_mul(other)

        n = max(len(self.array), len(other.array))
        half = (n + 1) // 2

        low1, high1 = self.array[:half], self.array[half:]
        low2, high2 = other.array[:half], other.array[half:]

        low1_bi = BigInteger(low1)
        high1_bi = BigInteger(high1)
        low2_bi = BigInteger(low2)
        high2_bi = BigInteger(high2)

        z0 = low1_bi.karatsuba_mul(low2_bi)
        z1 = (low1_bi + high1_bi).karatsuba_mul(low2_bi + high2_bi)
        z2 = high1_bi.karatsuba_mul(high2_bi)

        return z2.shift_left(2 * half * 32) + ((z1 - z2 - z0).shift_left(half * 32)) + z0

    def shift_left(self, shifts):
        num_whole_ints = shifts // 32
        bit_shifts = shifts % 32

        n = len(self.array)
        new_array = [0] * (n + num_whole_ints + 1)

        for i in range(n):
            new_array[i + num_whole_ints] |= (self.array[i] << bit_shifts) & 0xFFFFFFFF
            if i + num_whole_ints + 1 < len(new_array):
                new_array[i + num_whole_ints + 1] |= (self.array[i] >> (32 - bit_shifts)) & 0xFFFFFFFF

        while len(new_array) > 1 and new_array[-1] == 0:
            new_array.pop()

        return BigInteger(new_array)

    def shift_right(self, shifts):
        if shifts < 0:
            raise ValueError("Зсув не може бути від'ємним")
        num_whole_ints = shifts // 32
        bit_shifts = shifts % 32

        new_array = []
        for i in range(num_whole_ints, len(self.array)):
            element = self.array[i] >> bit_shifts
            if i + 1 < len(self.array):
                element |= (self.array[i + 1] << (32 - bit_shifts)) & 0xFFFFFFFF
            new_array.append(element)

        return BigInteger(new_array)

    def long_square(self):
        n = len(self.array)
        result = [0] * (2 * n)
        for i in range(n):
            carry = 0
            for j in range(i + 1, n):
                temp = 2 * self.array[i] * self.array[j] + result[i + j] + carry
                result[i + j] = temp & 0xFFFFFFFF
                carry = temp >> 32
            result[i + n] = carry

            temp = self.array[i] * self.array[i] + result[2 * i] + carry
            result[2 * i] = temp & 0xFFFFFFFF
            carry = temp >> 32
            result[2 * i + 1] += carry

        while len(result) > 1 and result[-1] == 0:
            result.pop()

        return BigInteger(result)

    def long_div_mod(self, B):
        if B == BigInteger(0):
            raise ValueError("Ділення на нуль")

        R = BigInteger(self.array[:])
        Q = BigInteger(0)
        k = B.bit_length()

        while R >= B:
            t = R.bit_length()
            if t < k:
                break

            shift = t - k
            C = B.shift_left(shift)

            while R < C:
                shift -= 1
                C = B.shift_left(shift)

            if R >= C:
                R -= C
                if shift >= 0:
                    if shift < 1024:
                        Q.array[shift // 32] |= (1 << (shift % 32))
                    else:
                        #Розширення масиву Q, якщо зсув виходить за межі довжини
                        extra_length = (shift // 32) + 1 - len(Q.array)
                        Q.array.extend([0] * extra_length)
                        Q.array[shift // 32] |= (1 << (shift % 32))
        return Q, R

    def long_div_mod2(self, other):
        k = other.bit_length()
        # print("K = ", k)
        R = BigInteger(self.array)
        Q = BigInteger([0] * len(self.array))
        while R.compare(other) == 1 or R.compare(other) == 0:
            t = R.bit_length()
            # print("T: ", t)
            # print("R: ", R)
            C = other.shift_left(t - k)
            if R.compare(C) == -1:
                t = t - 1
                C = other.shift_left(t - k)
            R = R - C
            # print("C: ", C)
            power = BigInteger([0] * len(self.array))
            power.array[0] = 1
            power = power.shift_left(t - k)
            Q = Q + power
            # print(Q, R)
        return Q, R

    def long_power_window(base, exponent):
        exponent_bits = exponent.to_binary_array()
        D = [BigInteger(1), base]
        for i in range(2, 2 ** 16):
            D.append(D[i - 1].long_mul(base))
        result = BigInteger(1)
        m = len(exponent_bits)
        for i in range(m - 1, -1, -1):
            result = result.long_mul(D[exponent_bits[i]])

            if i > 0:
                for k in range(16):
                    result = result.long_mul(result)

        return result

    def gcd(self, other):
        d = BigInteger("1")
        new_self = BigInteger(self.array)
        new_other = BigInteger(other.array)
        two = BigInteger("2")
        while new_self.array[0] & 1 == 0 and new_other.array[0] & 1 == 0:
            new_self = new_self.shift_right(1)
            new_other = new_other.shift_right(1)
            d = d * two
            # print("D: ", d)
            # print("Length D:", len(d.array))
        while new_self.array[0] & 1 == 0:
            new_self = new_self.shift_right(1)
        while new_other != BigInteger('0'):
            while new_other.array[0] & 1 == 0:
                new_other = new_other.shift_right(1)
            if new_self.compare(new_other) == 1:
                new_self, new_other = new_other, (new_self - new_other)
            else:
                new_self, new_other = new_self, (new_other - new_self)
        d = d.long_mul(new_self)
        return d

    def lcm(self, other):
        if self == BigInteger(0) or other == BigInteger(0):
            return BigInteger(0)
        product = self.long_mul(other)
        gcd_value = self.gcd(other)

        if gcd_value == BigInteger(0):
            raise ValueError("НСД не може бути нулем")

        lcm_value, remainder = product.long_div_mod2(gcd_value)
        return lcm_value

    def calculate_mu(self):
        n = self.bit_length()
        result = BigInteger("1")
        result = result.shift_left(2 * n)
        new_res, _ = result.long_div_mod2(self)
        return new_res

    def shift_low(self, shift: int):
        result = BigInteger("0")
        for i in range(32-1, shift, -1):
            result.array[i-shift] = self.array[i]
        return result

    def barrett_reduction(self, modulo):
        if self.compare(modulo) == -1:
            print("Modulo is bigger than number")
            return self
        length_modulo = modulo.length()
        q = self.shift_low(length_modulo - 1)
        mu = modulo.calculate_mu()
        q = q.long_mul(mu)
        q = q.shift_low(length_modulo + 1)
        r = self - (q.long_mul(modulo))
        while r.compare(modulo) == 1:
            r = r - modulo
            # print(r)
        return r

    def mod(self, mod):
        return self.barrett_reduction(mod)

    def kolxozniy_mod(self, mod):
       q, r = self.long_div_mod2(mod)
       return r

    def add_mod(self, other, mod):
        result = self + other
        return result.kolxozniy_mod(mod)

    def sub_mod(self, other, mod):
        result = self - other
        return result.kolxozniy_mod(mod)

    def mul_mod(self, other, mod):
        result = self.long_mul(other)
        return result.kolxozniy_mod(mod)

    def square_mod(self, mod):
        result = self.long_square()
        return result.kolxozniy_mod(mod)

    def power_mod(self, other, modulo):
        result = BigInteger("1")
        for i in range(other.bit_length() - 1, -1, -1):
            num = other.array[i // 32] >> i % 32
            num = num & 1
            # print(result)
            if num == 1:
                result = self.mul_mod(result, modulo)
            if i > 0:
                result = result.mul_mod(result, modulo)
        return result

def test_long_div_mod_simple():
    a = BigInteger(123456789)
    b = BigInteger(12345)
    q, r = a.long_div_mod(b)
    print(f"Ділення {a} на {b}:")
    print(f"Частка (q): {q}")
    print(f"Залишок (r): {r}")

def test_shift_left():
        a = BigInteger("1000000000000000000000000")
        shifts = 32
        result = a.shift_left(shifts)
        print(f"Зсув {a} вліво на {shifts} бітів: {result}")


def test_identity():
    a = BigInteger("123456789ABCDEF")
    b = BigInteger("FEDCBA9876543210")
    c = BigInteger("ABCDEF123456789")

    left_side = (a + b).long_mul(c)
    right_side = a.long_mul(c) + b.long_mul(c)

    print("(a+b)c = ", left_side, "\na*c+b*c = ", right_side)

    a = BigInteger("123456789ABCDEF")
    n = 100
    sum_a = BigInteger(0)
    for i in range(n):
        sum_a += a
        print(f"Сума на кроці {i + 1}: {sum_a}")

    n_bi = BigInteger("64")
    prod_a = a.long_mul(n_bi)
    print(f"Множення n * a: {prod_a}")

def measure_time(func, *args):
    start_time = time.perf_counter()
    func(*args)
    end_time = time.perf_counter()
    return end_time - start_time

# Використання:
def main():
    hex1 = BigInteger("49e8fbc709682fd27b5374521000a9f7a84c1e31156eaf661db2cef3e738e9a05ed540487a805dd5098d19b5dd1eed610cff655279e2be39fb520c7713eb41258886210005a46e6de9311231b85da6d4f32c028847aa64bc04458861be442512db2056bae4a1d44d10d7013ddb5f8dcab1cc17f535d080974a219d4b0177fbf9")
    hex2 = BigInteger("3e3d9a7f43698b6057bf789e640c2b779a6990ca3b323b89fba7297f5e9c86e635ec6b5f859c1a6144066ed009e884d7db0c82d79c306fc3745240ff8a31240923c8db248f05a4003ec9ef8e579636c2ad9561f24d2328d0ffbe3b3c66bd003d8150fee34de21a037af10fa5cd66042294404c3fcd5eac9eee462611cf479df7")
    hex3 = BigInteger("3")
    hex4 = BigInteger("1")
    mod = BigInteger("d3a518e47135c29e70e5295c2e14e4dd0e1e9329c6788b6422b3e9b2e933e8f480fa9ebac93f72eea89b659ce5e1dee1d1626ef0d17449edf87f2d647720fd47cb811c1087ab4d4374d6e7883a46b4e1c49aa05b44863d43c66d63e2d9160ed3dbec0e1e27d8d9e3b69a65d39eeb0675e45e3e67a45d503eab92bcbc7f64f67")
    mod2 = BigInteger("dffffffffffff448ed9a4")
    hex5 = BigInteger("8703a1e982f278420c2d60ca7a0ed76c91855e3147b50357074a04eaf6515f07c1d8967674c7577d4112652e8135d145329f0dae738f75c35004a154f1c43449db87b6be0f3ebf5b3ba1016f0a04a10c7ea76c3d30eedb34b1e6e1009b3ff5c987fa313097485e6f8c78744e2f49df62d13ad204e00f731bae0e085c353d8d7")
    hex6 = BigInteger("385710ff56ab26420c2d60ca7a0ed76c91855e3147b50357074a04eaf6515f07c1d8967674c7577d4112652e8135d145329f0dae738f75c35004a154f1c43449db87b6be0f3ebf5b3ba1016f0a04a10c7ea76c3d30eedb34b1e6e1009b3ff5c987fa313097485e6f8c78744e2f49df62d13ad204e00f731bae0e085c353d8d7")
    hex7 = BigInteger("d47380bba2884038ff858308df038023857ce4380958d2110984907b5625309d956521bab4157b8b1ece04043249a3de148d88a942744cf56a0fe4ced2b41a0bd38bce7d0be1055cf5de38f2a588c2c9a79a75011058c320a7b661c6ce1c36c7d870758307e5d2cf07d9b6e8d529779b6b2910dd17b6766a7efee215a98cac3")
    hex8 = BigInteger("e70076b15f9575d21de39d5c429799bbcddb867016de2248e3cfde73a4d70c8636a9e41abe671e7b9fb4739a5ff64df9d0d3a64e0c9b20bfe58f1c62b28477ee9fd202010bac440adf3ca016a32db844f23dec2ab93ae869a6262fc23c5ce419807cdba930a5433884e3b34b22477289bd3a7712cdd4b4110bd9887e7428fdf")
    hex9 = BigInteger("9827189312998fdfa89083209809127dd8381209ab9893278")
    hex10 = BigInteger("4097093274002fa890128189c74723bdc832baa8328039199")
    hex11 = BigInteger("af478184")
    hex12 = BigInteger("42fca8da")
    hex22 = BigInteger("49e8fbc709682f0177fbfd27b5374521000a9f7a84c1e31156eaf661db2cef3e738e9a05ed540487a805dd5098d19b5dd1eed610cff655279e2be39fb520c7713eb41258886210005a46e6de9311231b85da6d4f32c028847aa64bc04458861be442512db2056bae4a1d44d10d7013ddb5f8dcab1cc17f535d080974a219d4b")

    A = BigInteger("658ec5e5d8f126d692936c196bc1be68fdbc7483d7f1035c8e636c36ed5d4d0f0f69a0fa8158f4d0967e3ebd23aa4081f14540fb4f4724140e38ab2a40d33e807028b2f40b1e5362c392348d7cd81dde9ec6a79e1f4abb8b706ea0d63d30f0663a2ca1ff673d8889bc315853fca663a2c05f46c87657f0fea4ec2aafe8bbf3ac")
    B = BigInteger("f5aa1bd307eedf96db133a218aa605a0edb6de4fa9d43d100cd75990b3c9b72347ff83796c2f886b4a58f312b8bdbdbcaf500790eee9add7165837032d2bd268e9a73cb50dca7a065abb515a18f8783c9f1bdaa5400a2b2f06cc42a2b38f41599d5bab219aaff407f6c283d479de944f8d039233709e21e30aa380b98026ac33")
    C = BigInteger("5bffd2ad88c901a224caba35ba09c26ae6be9c06dae976a0fc91b7e6f5076559813cb94d2b33e86c9bf1afabc4598e769fd3e7c27bc45bbeab5e78ce48fabe89ef514ff65c64da6e6858a91600de5b4091b219b88ff502fd166ea1ef805e37bc0695d17348823898c0a7bfe217d7980ca93b724b2aecec6c4f0165e9b30002e2")

    print("Add:", A+B)
    print("Sub:", A-B)
    print("-Sub:", B - A)
    print("Mul:", A.long_mul(B))
    q, r = A.long_div_mod2(B)
    print("Division A/B: q = ", q, "r = ", r)
    q1, r1 = B.long_div_mod2(A)
    print("Division B/A: q = ", q1, "r = ", r1)

    print("\nAddMod:", A.add_mod(B, C))
    print("SubMod:", A.sub_mod(B, C))
    print("-SubMod:", B.sub_mod(A, C))
    print("MulMod:", A.mul_mod(B, C))
    print("PowMod:", A.power_mod(B, C))







    # zero = BigInteger(0)
    # one = BigInteger(1)
    # print("Zero:", zero)
    # print("One:", one)

    # print("Addition:", hex1 + hex2)
    # print("Subtraction:", hex1 - hex2)
    # print("If a>b: 1\nIf a<b: -1\nIf a=b: 0")
    # print("Comparison:", hex1.compare(hex1))
    # print("Slow product:", hex1.long_mul(hex2))
    # print("Square:", hex1.long_square())
    # print("Fast product:", hex1.karatsuba_mul(hex2))
    # q, r = hex1.long_div_mod2(hex2)
    # print("Division:\nQ =", q, "\nR =", r)
    # q1, r1 = hex1.long_div_mod2(hex4)
    # print("Division:\nQ =", q1, "\nR =", r1)
    # print("Shift left:", hex1.shift_left(3))
    # print("Shift right:", hex4.shift_right(1))

    #print("Power:", hex4.long_power_window(hex3))

    # print("GCD: ", hex1.gcd(hex2))
    # print("LCM: ", hex1.lcm(hex2))
    #
    # print("Mod:", hex1.barrett_reduction(hex2))
    # print("AddMod:", hex1.add_mod(hex2, mod))
    # print("MulMod:", hex1.mul_mod(hex2, mod))
    #
    # print("mod:", hex1.kolxozniy_mod(hex2))
    #
    # print("AddMod:", hex1.add_mod(hex2, mod))
    # print("SubMod:", hex1.sub_mod(hex2, mod))
    # print("MulMod:", hex11.mul_mod(hex12, mod2))
    # print("SquareMod:", hex11.square_mod(hex12))
    # print("PowMod:", hex12.power_mod(hex3, mod2))


    operations = {
        "Addition": lambda: hex1 + hex2,
        "Subtraction": lambda: hex1 - hex2,
        "Slow product": lambda: hex1.long_mul(hex2),
        "Square": lambda: hex1.long_square(),
        "Fast product": lambda: hex1.karatsuba_mul(hex2),
        "Division": lambda: hex1.long_div_mod(hex2),
        "Shift left": lambda: hex1.shift_left(3),
        "Shift right": lambda: hex1.shift_right(3),
        "GCD": lambda: hex1.gcd(hex2),
        "LCM": lambda: hex1.lcm(hex2),
        "Barrett Reduction": lambda: hex3.barrett_reduction(hex4),
        "mod": lambda: hex3.mod(hex4),
        "AddMod": lambda: hex1.add_mod(hex2, hex2),
        "SubMod": lambda: hex1.sub_mod(hex2, hex2),
        "MulMod": lambda: hex4.mul_mod(hex5, hex5),
        "SquareMod": lambda: hex4.square_mod(hex5),
        "PowMod": lambda: hex11.power_mod(hex3, mod2)
    }

    # for op_name, op_func in operations.items():
    #     elapsed_time = measure_time(op_func)
    #     cpu_cycles = elapsed_time * cpu_clock_speed * 10 ** 6
    #     print(f"{op_name}: Time = {elapsed_time:.6f} seconds, CPU Cycles = {cpu_cycles:.0f}")

    #test_identity()
    #test_long_div_mod_simple()
    #test_shift_left()


if __name__ == "__main__":
    cpu_clock_speed = 2.0
    main()