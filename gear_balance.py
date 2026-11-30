"""Shared progression: three enhancement steps equal the next equipment tier."""
MAX_ENHANCEMENT = 5
STAT_POINTS = {
 'drill': (1.0,1.6,2.6,4.2,5.8,7.4),
 'armor': (1.0,.74,.50,.30,.18,.12),
 'oxygen': (100,125,150,200,250,300),
 'drain': (1.0,.90,.78,.64,.52,.40),
}
UPGRADE_COINS = {
 1:(12,20,32,55,85), 2:(28,45,70,110,165),
 3:(60,90,135,200,290), 4:(120,200,320,480,700),
}
PERSONAL_CHIPS = (2,3,5,8,12)
PLANET_OXYGEN = {'earth':1,'venus':1.2,'mars':1.2,'mercury':1.4,'jupiter':1.7,
                 'saturn':1.9,'uranus':2.2,'neptune':2.4,'sun':3.0}
RECOMMENDED = {'earth':(1,0),'venus':(2,0),'mars':(2,0),'mercury':(2,0),
               'jupiter':(3,0),'saturn':(3,0),'uranus':(3,3),'neptune':(3,3),'sun':(4,3)}


def rank(image):
    return 4 if image.endswith('_03') else 3 if image.endswith('_advanced') else 2 if image.endswith('_02') else 1


def gear_stat(image, level, stat):
    points=(rank(image)-1)*3+min(MAX_ENHANCEMENT,max(0,level or 0))
    index,remainder=divmod(points,3)
    values=STAT_POINTS[stat]
    return values[index]+(values[index+1]-values[index])*remainder/3


def enhancement_cost(image,level):
    return UPGRADE_COINS[rank(image)][min(4,max(0,level))]


def performance(image,level):
    category=image.split('_')[1]
    if category=='drill': value=gear_stat(image,level,'drill')/gear_stat(image,0,'drill')
    elif category=='suit': value=gear_stat(image,0,'armor')/gear_stat(image,level,'armor')
    else: value=(gear_stat(image,level,'oxygen')/gear_stat(image,level,'drain'))/(gear_stat(image,0,'oxygen')/gear_stat(image,0,'drain'))
    return round(value*100)
