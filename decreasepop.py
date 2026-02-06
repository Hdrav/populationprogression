import math

def clamp(n, smallest, largest): return max(smallest, min(n, largest))


def bellcurve(value,offset,height,max,rapidity):
    return ( offset+height*math.exp(-pow((value-max),2)/rapidity) )

def piecewisef(x: float) -> float:
     # clamp optional in [0, 1]
    if x < 0.0:
        x = 0.0
    elif x > 1.0:
        x = 1.0

    if x < 0.25:
        # 0 -> 0.02
        return 0.08 * x
    elif x < 0.6:
        # 0.02 -> 0.3
        return 0.02 + 0.8 * (x - 0.25)
    else:
        # 0.3 -> 0.2
        return 0.3 - 0.25 * (x - 0.6)

def expon_norm(numb,value,exp,lowexp=-1):
    if lowexp!= -1:
        return (numb-math.exp(exp*value))/(numb-math.exp(exp))
    else:
                return (numb-math.exp(exp*value))/(numb-math.exp(lowexp))

def norm(rangevalue,value):
    return (rangevalue-value)/rangevalue

def proximity_to_lowbase(start, lowbase, width=0.15):
    """
    width = 0.15 => stronger effect line around ±15% di lowbase.
    Ex: lowbase=100 -> relevant effect between ~85 and ~115.
    """
    if lowbase <= 0:
        return 0.0
    x = abs(start - lowbase) / (lowbase * width)
    return math.exp(-(x * x))  # gauss bump


def apply_one_more_step_near_lowbase(pMax, pMin_ratio, gamma, start, lowbase, width=0.25):
    q = proximity_to_lowbase(start, lowbase, width)  # 0..1

    # estimate N with the curve (pMin = ratio * pMax)
    R = pMin_ratio #R is practically pMin
    avg = R + (1.0 - R) / (gamma + 1.0)
    N_est = 1.0 / max(1e-9, pMax * avg)

    # factor that at q=1 becomes ~N/(N+1) => +1 round (circa)
    scale = 1.0 - q * (0.8 / (N_est + 0.8))  # equivalent to lerp(1, N/(N+1), q)

    return pMax * scale

def speed_up_one_round_for_low_survival(pMax, pMin_ratio, gamma, survivalscore,
                                        s_ref=0.45, s_fast=0.20,
                                        delta_rounds=1.0, max_boost=1.6):
    """
    - a survivalscore >= s_ref: nessun boost
    - a survivalscore <= s_fast: ~1 round in meno (delta_rounds)
    - nel mezzo: interpolazione
    """
    s = clamp(survivalscore, 0.0, 1.0)
    if s >= s_ref:
        return pMax

    # t in [0..1], t=1 quando s <= s_fast
    t = clamp((s_ref - s) / (s_ref - s_fast), 0.0, 1.0)
    delta = delta_rounds * t

    R = pMin_ratio
    avg = R + (1.0 - R) / (gamma + 1.0)
    N_est = 1.0 / max(1e-9, pMax * avg)

    # target: N - delta (minimo per evitare divisioni assurde)
    N_target = max(1.1, N_est - delta)

    # se N ~ 6 e vuoi 5 -> scale = 6/5 = 1.2
    scale = N_est / N_target
    scale = min(scale, max_boost)

    return pMax * scale



def simulation_red_geom(start,lowbase,ffract,survivalscore,size):
    r=start
    '''pMin=min(1,(1/(min(200,fract)*(1-survivalscore))))
    print(f"pMin per {start} è: {pMin:.3g} \n fract era: {1/(fract):.3g} \n") '''
    print(f"starting fract: {ffract}")
    eps = 1e-9
    clamp_multbell=clamp(start/(lowbase*12),0.0,1)
    '''  count_exp_bell=bellcurve(
        expon_norm(1,clamp_multbell,-4,-3),
        0.0,
        0.95,
        0.85,
        0.05
    )'''

    '''clamping gamma'''
    gamma_fast = 0.3  # forte subito
    gamma_slow = 3.5  # più lento all'inizio
    s = clamp(survivalscore, 0.0, 1.0)
    t = s**4
    gamma = gamma_fast + (gamma_slow - gamma_fast) * t

    min_abs=3

    i=0

    
    u = clamp((ffract - 0.2) / 0.8, 0.0, 1.0) 
    pMax_small = 0.35  # quando start è piccolo (meno step)
    pMax_large = 0.18 # quando start è grande (più step)
    u = u**2
    P_BOOST = 1.2
    pMax = pMax_small + (pMax_large - pMax_small) * u
    pMax = clamp(pMax * P_BOOST, 0.02, 0.95)
    P_MIN_RATIO = 0.4

    pMax = speed_up_one_round_for_low_survival(
        pMax, P_MIN_RATIO, gamma, survivalscore,
        s_ref=0.45, s_fast=0.20, delta_rounds=1.0
    )

    pMax = apply_one_more_step_near_lowbase(
        pMax=pMax,
        pMin_ratio=P_MIN_RATIO,
        gamma=gamma,
        start=start,
        lowbase=lowbase,
        width=0.15     
    )   

    pMin = P_MIN_RATIO * pMax


    ''' pMax=ffract-clampred
    pMin=(pMax*0.2)'''
    print(f"pMin per {start} è: {pMin:.3g} \n ") 
    print(f"pMax per {start} è: {pMax:.3g} \n ")


    while r > 0:
        prog = 1 - r/start
       # prog = math.clamp(prog, eps, 1.0)
        w = prog ** gamma              # w in (0,1]
        p = pMin + (pMax - pMin) * w
       # p = clamp(p, pMin, pMax)

        d = min(r, max(min_abs, float(start) * p))
        r -= d
        i += 1
        print(f"ridotto {i} volte: {r}")

    print("\n")
    

'''
def decreasing_D(population):
    d = 400/pow(population*0.005,1/2)
    if (d<1):
        return 1
    return d

'''


def logistic_finalfraction(lowbase,perclowbase,number):
    return (0.8/(1+math.exp(-1.8*(((number*perclowbase)/lowbase)-1.3))))+0.2


def simulation_withscore(score,maxfract=1):
    print("riduzioni L \n")
  #  simulation_red_geom(10000,100,maxfract*logistic_finalfraction(100,0.15,10000),score,"L")
    simulation_red_geom(30000,100,maxfract*logistic_finalfraction(100,0.10,30000),score,"L")
    simulation_red_geom(5000,100,maxfract*logistic_finalfraction(100,0.10,5000),score,"L")
    simulation_red_geom(2600,100,maxfract*logistic_finalfraction(100,0.10,2600),score,"L")
    simulation_red_geom(2200,100,maxfract*logistic_finalfraction(100,0.10,2200),score,"L")
    simulation_red_geom(1800,100,maxfract*logistic_finalfraction(100,0.10,1800),score,"L")
    simulation_red_geom(1500,100,maxfract*logistic_finalfraction(100,0.10,1500),score,"L")
    simulation_red_geom(900,100,maxfract*logistic_finalfraction(100,0.10,900),score,"L")
    simulation_red_geom(750,100,maxfract*logistic_finalfraction(100,0.10,750),score,"L")
    #simulation_red_geom(300,100,maxfract*logistic_finalfraction(100,0.10,300),score,"L")
    simulation_red_geom(100,100,maxfract*logistic_finalfraction(100,0.10,100),score,"L")
    """simulation_red_geom(20,100,maxfract*logistic_finalfraction(100,0.10,20),score,"L")
    simulation_red_geom(8,100,maxfract*logistic_finalfraction(100,0.10,8),score,"L")"""
    print("\n")

simulation_withscore(0.12)

'''
simulation_red_geom(20000,decreasing_D(20000,"S"),0.9,"S")
simulation_red_geom(5000,decreasing_D(5000,"S"),0.9,"S")
simulation_red_geom(2000,decreasing_D(2000,"S"),0.9,"S")
simulation_red_geom(1600,decreasing_D(1600,"S"),0.9,"S")
simulation_red_geom(400,decreasing_D(400,"S"),0.9,"S")
'''
'''
print("riduzioni S \n")
simulation_red_triangular(5000,decreasing_D(5000,"S"),0.5,"S")
simulation_red_triangular(2000,decreasing_D(2000,"S"),0.5,"S")
simulation_red_triangular(1600,decreasing_D(1600,"S"),0.5,"S")
simulation_red_triangular(400,decreasing_D(400,"S"),0.5,"S")
'''




#I expect population M to be 50% more
#I expect population S to be 100% more

'''
series1=gen_series()
series2=gen_series2(series1[-1])
seriescomp=series1+series2
for elem in seriescomp:
    print(f" increased perc:{elem}")
'''

'''
start=200
res=0
res=start
i=0
for decr in seriescomp:
    i+=1
    res=res-((res*decr)/100)
    if res<1:
        break
    print(f"ridotto {i} volte: {res}")
'''

'''
start=5000
res=0
res=start
arrayofred=gen_series()
for decr in arrayofred:

    res=res-((res*decr)/100)
    print(f"ridotto: {res}") '''

