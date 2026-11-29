SECTION "Indoor challenge conversations", ROMX, BANK[$3d]

; These conversation routines return carry only when the map should start
; its trainer battle. They never set defeat flags; EndTrainerBattle does so.
IndoorRocketConversation::
 CheckEvent EVENT_BEAT_ROCKET_HIDEOUT_3_TRAINER_0
 jr nz, .already
 ld hl, IndoorRocketClaimMoon
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jr z, .believed
 ld hl, IndoorRocketClaimTruth
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jr z, .suspicious
 ld hl, IndoorRocketClaimFish
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jr z, .believed
.suspicious
 ld hl, IndoorRocketSuspicious
 call PrintText
 scf
 ret
.believed
 ld hl, IndoorRocketBelieved
 call PrintText
 and a
 ret
.already
 ld hl, IndoorAlreadyFought
 call PrintText
 and a
 ret

IndoorGamblerConversation::
 ld hl, IndoorGamblerInvite
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jp nz, .done
 ld hl, IndoorChooseRock
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 ld a, 0 ; Rock
 jr z, .chosen
 ld hl, IndoorChoosePaper
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 ld a, 1 ; Paper
 jr z, .chosen
 inc a ; Scissors
.chosen
 push af
.roll
 call Random
 cp 255 ; 255 outcomes are exactly divisible by three
 jr nc, .roll
.modulo
 cp 3
 jr c, .opponent
 sub 3
 jr .modulo
.opponent
 ld b, a
 pop af
 ld c, a
 push bc
 ld hl, IndoorOpponentRock
 ld a, b
 and a
 jr z, .announce
 ld hl, IndoorOpponentPaper
 dec a
 jr z, .announce
 ld hl, IndoorOpponentScissors
.announce
 call PrintText
 pop bc
 ld a, c
 sub b
 jr nc, .compare
 add 3
.compare
 and a
 jr z, .tie
 cp 1
 jr z, .win
 ; Lost: battle at most once, but keep allowing future games.
 CheckEvent EVENT_DINER_BATTLE_STARTED ; the battle is offered only once, even after a loss
 jr nz, .already
 SetEvent EVENT_DINER_BATTLE_STARTED
 ld hl, IndoorGamblerLost
 call PrintText
 scf
 ret
.tie
 ld hl, IndoorGamblerTie
 call PrintText
 jr .done
.win
 CheckEvent EVENT_GOT_DINER_ETHER
 jr nz, .prizeTaken
 lb bc, ETHER, 1
 call GiveItem
 jr nc, .bagFull
 SetEvent EVENT_GOT_DINER_ETHER
 ld hl, IndoorGamblerPrize
 call PrintText
 jr .done
.prizeTaken
 ld hl, IndoorGamblerWonAgain
 call PrintText
 jr .done
.bagFull
 ld hl, IndoorBagFull
 call PrintText
 jr .done
.already
 ld hl, IndoorGamblerLostAgain
 call PrintText
.done
 and a
 ret

IndoorSoldierConversation::
 ld hl, IndoorSoldierInvite
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jr nz, .done
 ld hl, IndoorSoldierQuestion1
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jr nz, .failed
 ld hl, IndoorSoldierQuestion2
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jr z, .failed
 ld hl, IndoorSoldierQuestion3
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 jr nz, .failed
 CheckEvent EVENT_GOT_SOLDIER_POTION
 jr nz, .prizeTaken
 lb bc, SUPER_POTION, 1
 call GiveItem
 jr nc, .bagFull
 SetEvent EVENT_GOT_SOLDIER_POTION
 ld hl, IndoorSoldierPrize
 call PrintText
 jr .done
.failed
 CheckEvent EVENT_SOLDIER_BATTLE_STARTED ; a failed interrogation can start only one battle
 jr nz, .already
 SetEvent EVENT_SOLDIER_BATTLE_STARTED
 ld hl, IndoorSoldierFailed
 call PrintText
 scf
 ret
.already
 ld hl, IndoorSoldierRetry
 call PrintText
 jr .done
.prizeTaken
 ld hl, IndoorSoldierPassedAgain
 call PrintText
 jr .done
.bagFull
 ld hl, IndoorBagFull
 call PrintText
.done
 and a
 ret

; The captured flags remain set even if the player later releases a Pokemon.
IndoorNerdEarlyConversation::
 CheckEvent EVENT_DEFEATED_PEWTER_COLLECTOR
 jr nz, .already
 ld hl, IndoorNerdEarlyHint
 call PrintText
 ld a, [wPokedexOwned + (DEX_MAREEP - 1) / 8]
 bit 1, a ; (DEX_MAREEP - 1) % 8
 jr z, .missing
 ld a, [wPokedexOwned + (DEX_EMBEAR - 1) / 8]
 bit 3, a ; (DEX_EMBEAR - 1) % 8
 jr z, .missing
 ld a, [wPokedexOwned + (DEX_HOPPIP - 1) / 8]
 bit 6, a ; (DEX_HOPPIP - 1) % 8
 jr z, .missing
 jr IndoorNerdChallenge
.missing
 ld hl, IndoorNerdMissing
 call PrintText
 and a
 ret
.already
 ld hl, IndoorAlreadyFought
 call PrintText
 and a
 ret

IndoorNerdLateConversation::
 CheckEvent EVENT_DEFEATED_VERMILION_COLLECTOR
 jr nz, .already
 ld hl, IndoorNerdLateHint
 call PrintText
 ld a, [wPokedexOwned + (DEX_PHANPY - 1) / 8]
 bit 1, a ; (DEX_PHANPY - 1) % 8
 jr z, .missing
 ld a, [wPokedexOwned + (DEX_TYKER - 1) / 8]
 bit 7, a ; (DEX_TYKER - 1) % 8
 jr z, .missing
 ld a, [wPokedexOwned + (DEX_GARMIC - 1) / 8]
 bit 4, a ; (DEX_GARMIC - 1) % 8
 jr z, .missing
 jr IndoorNerdChallenge
.missing
 ld hl, IndoorNerdMissing
 call PrintText
 and a
 ret
.already
 ld hl, IndoorAlreadyFought
 call PrintText
 and a
 ret
IndoorNerdChallenge:
 ld hl, IndoorNerdReady
 call PrintText
 call YesNoChoice
 ld a, [wCurrentMenuItem]
 and a
 ret nz
 scf
 ret

IndoorRocketClaimMoon:
 text "I'm a MOON KING"
 line "inspecting hats!"
 para "Tell him that?"
 done
IndoorRocketClaimTruth:
 text "I'm here to stop"
 line "TEAM ROCKET."
 para "Tell him that?"
 done
IndoorRocketClaimFish:
 text "I'm a MAGIKARP"
 line "in a disguise!"
 para "Tell him that?"
 done
IndoorRocketBelieved:
 text "Amazing! Sorry,"
 line "please go ahead!"
 done
IndoorRocketSuspicious:
 text "That sounds way"
 line "too believable!"
 cont "You're an enemy!"
 done
IndoorAlreadyFought:
 text "That was quite a"
 line "battle!"
 done
IndoorGamblerInvite:
 text "Rock, paper, or"
 line "scissors? Win a"
 cont "prize. First loss:"
 cont "battle! Play?"
 done
IndoorChooseRock:
 text "Choose ROCK?"
 done
IndoorChoosePaper:
 text "Choose PAPER?"
 line "No means SCISSORS."
 done
IndoorOpponentRock:
 text "I chose ROCK!"
 done
IndoorOpponentPaper:
 text "I chose PAPER!"
 done
IndoorOpponentScissors:
 text "I chose SCISSORS!"
 done
IndoorGamblerLost:
 text "You lost! Now"
 line "let's battle!"
 done
IndoorGamblerLostAgain:
 text "You lost! We have"
 line "already battled."
 cont "Try again!"
 done
IndoorGamblerTie:
 text "A tie! Play again"
 line "if you like."
 done
IndoorGamblerPrize:
 text "You won an ETHER!"
 done
IndoorGamblerWonAgain:
 text "You win again!"
 line "The prize is gone."
 done
IndoorBagFull:
 text "Your BAG is full."
 line "Try again later."
 done
IndoorSoldierInvite:
 text "Halt! Enemy spy?"
 line "Answer my test?"
 done
IndoorSoldierQuestion1:
 text "Is PEWTER's GYM"
 line "led by BROCK?"
 done
IndoorSoldierQuestion2:
 text "Is MAGIKARP a"
 line "FIRE type?"
 done
IndoorSoldierQuestion3:
 text "Does WATER beat"
 line "FIRE?"
 done
IndoorSoldierFailed:
 text "Wrong! You're an"
 line "enemy spy! Battle!"
 done
IndoorSoldierRetry:
 text "Wrong again! But"
 line "we already fought."
 cont "Try my test again."
 done
IndoorSoldierPrize:
 text "You're cleared!"
 line "SUPER POTION for"
 cont "your trouble."
 done
IndoorSoldierPassedAgain:
 text "Still cleared!"
 line "Stay safe."
 done
IndoorNerdEarlyHint:
 text "Catch these three"
 line "and I'll battle:"
 para "MAREEP: ROUTE 2."
 line "EMBEAR: ROUTE 3."
 cont "HOPPIP: ROUTE 5"
 cont "or ROUTE 6."
 done
IndoorNerdLateHint:
 text "Catch these three"
 line "and I'll battle:"
 para "PHANPY: ROUTE 9."
 line "TYKER: ROUTE 10."
 cont "GARMIC: SEAFOAM"
 cont "ISLANDS' caves."
 done
IndoorNerdMissing:
 text "Check their DEX"
 line "entries, then"
 cont "come back!"
 done
IndoorNerdReady:
 text "You caught all"
 line "three! Battle?"
 done
