import random
from math import isqrt, ceil, log2
from django.shortcuts import render, redirect

# ---------------------------------------------------------
# DEFAULT SETTINGS: used when the player has not chosen a range yet
# ---------------------------------------------------------
DEFAULT_MIN = 1
DEFAULT_MAX = 50
LIMIT_MAX = 1000000      # biggest number a player is allowed to choose


def calc_attempts(lo, hi):
    size = hi - lo + 1          # how many numbers are in the range

    if size <= 10:
        return 3                # 1-10   -> 3 attempts
    elif size <= 100:
        return 5                # 1-100  -> 5 attempts
    elif size <= 1000:
        return 10               # 1-1000 -> 10 attempts
    else:
        # bigger than 1000: add 1 attempt each time the range grows 10x
        return 10 + ceil(log2(size / 1000))


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------
def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n ** 0.5) + 1):
        if n % i == 0:
            return False
    return True


def largest_odd_divisor(n):
    while n % 2 == 0:
        n //= 2
    return n


def largest_prime_factor(n):
    if n < 2:
        return n
    factor = 1
    d = 2
    while d * d <= n:
        while n % d == 0:
            factor = d
            n //= d
        d += 1
    return n if n > 1 else factor


# ---------------------------------------------------------
# HINTS: now they know the range (lo = smallest, hi = biggest)
# ---------------------------------------------------------
def build_hint_pool(n, lo, hi):
    pool = []

    # Multiples
    for k in range(2, 13):
        if n % k == 0:
            pool.append(f"It is a multiple of {k}.")
        else:
            pool.append(f"It is NOT a multiple of {k}.")

    # Remainders
    k = random.choice((2,4))
    pool.append(f"Divide it by {k} and the remainder is {n % k}.")

    # Odd, even, prime
    pool.append(f"It is an {'odd' if n % 2 else 'even'} number.")
    pool.append(f"It {'is' if is_prime(n) else 'is NOT'} a prime number.")

    # Digits
    digit_sum = sum(int(d) for d in str(n))
    digit_product = 1
    for d in str(n):
        digit_product *= int(d)
    pool.append(f"Add its digits and you get {digit_sum}.")
    pool.append(f"Multiply its digits and you get {digit_product}.")
    pool.append(f"Its last digit is {n % 10}.")
    pool.append(f"It is {n % 10} more than a multiple of 10.")
    pool.append(f"It has {len(str(n))} digit(s).")
    if len(str(n)) > 1:
        pool.append(f"Its first digit is {str(n)[0]}.")

    # Size hints: these now use the player's own range
    mid = (lo + hi) // 2
    pool.append(f"It is in the {'first' if n <= mid else 'second'} half of the range ({lo}-{mid} is the first half).")
    size = max(1, (hi - lo + 1) // 10)                 # split the range into about 10 blocks
    block_start = lo + (n - lo) // size * size
    block_end = min(block_start + size - 1, hi)
    pool.append(f"It lies between {block_start} and {block_end}.")
    pool.append(f"It is {abs(n - mid)} away from {mid} (the middle of the range).")
    pool.append(f"Half of it, ignoring any .5, is {n // 2}.")

    # Squares
    root = isqrt(n)
    if root * root == n:
        pool.append(f"It is a perfect square: {root} x {root}.")
    else:
        pool.append("It is NOT a perfect square.")
        pool.append(f"Its square root is between {root} and {root + 1}.")

    # Factors
    divisor_count = sum(1 for i in range(1, n + 1) if n % i == 0)
    pool.append(f"It has {divisor_count} divisors (counting 1 and itself).")
    pool.append(f"Its biggest prime factor is {largest_prime_factor(n)}.")
    pool.append(f"The biggest odd number that divides it is {largest_odd_divisor(n)}.")

    return pool


def get_hints(n, lo, hi, attempts):
    pool = build_hint_pool(n, lo, hi)
    return random.sample(pool, min(attempts, len(pool)))


# ---------------------------------------------------------
# START A NEW GAME with the chosen range
# ---------------------------------------------------------
def start_new_game(request, lo=DEFAULT_MIN, hi=DEFAULT_MAX):
    target = random.randint(lo, hi)
    attempts = calc_attempts(lo, hi)
    request.session['min_num'] = lo
    request.session['max_num'] = hi
    request.session['max_attempts'] = attempts
    request.session['target'] = target
    request.session['hints'] = get_hints(target, lo, hi, attempts)
    request.session['attempts'] = 0
    request.session['history'] = []
    request.session['finished'] = False
    request.session['won'] = False
    # CHANGED: muted starting message (was '' and '')
    request.session['message'] = f'Pick a number between {lo} and {hi}. You have {attempts} attempts.'
    request.session['status'] = 'muted'


# ---------------------------------------------------------
# NEW GAME: the form sends min and max here (POST).
# Play Again / Restart links (GET) keep the current range.
# ---------------------------------------------------------
def new_game_view(request):
    lo = request.session.get('min_num', DEFAULT_MIN)
    hi = request.session.get('max_num', DEFAULT_MAX)

    if request.method == 'POST':
        try:
            lo = int(request.POST.get('min_num', '').strip())
            hi = int(request.POST.get('max_num', '').strip())
        except ValueError:
            request.session['message'] = 'Please enter whole numbers for the range.'
            request.session['status'] = 'error'
            return redirect('game')

        if lo < 1:
            error = 'The smallest number must be 1 or more.'
        elif hi - lo < 4:
            error = 'The range is too small. Make it at least 5 numbers wide.'
        elif hi > LIMIT_MAX:
            error = f'The biggest number can be at most {LIMIT_MAX}.'
        else:
            error = None

        if error:
            request.session['message'] = error
            request.session['status'] = 'error'
            return redirect('game')

    start_new_game(request, lo, hi)
    return redirect('game')


# ---------------------------------------------------------
# MAIN GAME PAGE
# ---------------------------------------------------------
def game(request):
    needed = ('target', 'hints', 'min_num', 'max_num', 'max_attempts')
    if any(key not in request.session for key in needed):
        start_new_game(request)

    lo = request.session['min_num']
    hi = request.session['max_num']
    max_attempts = request.session['max_attempts']

    if request.method == 'POST' and not request.session['finished']:
        raw = request.POST.get('guess', '').strip()

        try:
            guess = int(raw)
        except ValueError:
            request.session['message'] = 'Please enter a valid whole number.'
            request.session['status'] = 'error'
            return redirect('game')

        if guess < lo or guess > hi:
            request.session['message'] = f'Your guess must be between {lo} and {hi}.'
            request.session['status'] = 'error'
            return redirect('game')

        target = request.session['target']
        request.session['attempts'] += 1
        attempts = request.session['attempts']

        if guess == target:
            hint = 'Correct'
            request.session['finished'] = True
            request.session['won'] = True
            request.session['message'] = f'🎉 You got it! The number was {target}. It took you {attempts} attempt(s).'
            request.session['status'] = 'success'
        else:
            hints = request.session['hints']
            hint = hints[min(attempts - 1, len(hints) - 1)]

            if attempts >= max_attempts:
                request.session['finished'] = True
                request.session['message'] = f'😞 Game over! The number was {target}.'
                request.session['status'] = 'error'
                request.session['jumpscare'] = True
            else:
                request.session['message'] = f'Wrong! Hint: {hint}'
                request.session['status'] = 'warning'

        history = request.session['history']
        history.append({'guess': guess, 'hint': hint})
        request.session['history'] = history
        request.session.modified = True
        return redirect('game')

    context = {
        'min_num': lo,
        'max_num': hi,
        'max_attempts': max_attempts,
        'attempts': request.session['attempts'],
        'remaining': max_attempts - request.session['attempts'],
        'history': request.session['history'],
        'finished': request.session['finished'],
        'message': request.session['message'],
        'status': request.session['status'],
        'jumpscare': request.session.pop('jumpscare', False),
    }
    return render(request, 'GuessMaster/game.html', context)