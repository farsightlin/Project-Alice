#pragma once
#include <string_view>
namespace fs_policy {
// Strength is relative to neutral. Unlisted pairs are neutral.
inline int stance(std::string_view job, std::string_view law) {
	bool worker = job=="craftsmen" || job=="labourers";
	bool employer = job=="capitalists";
	bool landed = job=="aristocrats";
	bool farm = job=="farmers";
	bool civil = job=="bureaucrats";
	bool educated = job=="clerks";
	bool church = job=="clergymen";
	bool army = job=="soldiers" || job=="officers";
	if(job=="minority_faith") return law=="moralism" ? -2 : law=="pluralism" ? 2 : law=="secularized" ? 1 : 0;
	if(law=="moralism") return church ? 2 : educated ? -1 : 0;
	if(law=="pro_atheism" || law=="secularized") return church ? -2 : educated ? 1 : 0;
	if(law=="yes_slavery") return job=="slaves" ? -2 : landed ? 2 : worker ? -1 : 0;
	if(law=="no_slavery") return worker ? 1 : landed ? -1 : 0;
	if(law=="yes_land_reform") return landed ? -2 : farm ? 2 : employer ? 1 : 0;
	if(law=="no_land_reform") return landed ? 1 : farm ? -1 : 0;
	if(law=="yes_admin_reform") return civil ? 2 : landed ? -1 : 0;
	if(law=="yes_finance_reform" || law=="finance_reform_two") return employer || educated ? (law=="finance_reform_two" ? 2 : 1) : landed ? -1 : 0;
	if(law=="yes_education_reform") return educated ? 2 : church ? -1 : worker || farm ? 1 : 0;
	if(law=="yes_transport_improv" || law=="yes_pre_indust" || law=="yes_industrial_construction") return employer ? 2 : worker ? 1 : landed ? -1 : 0;
	if(law=="yes_meeting" || law=="free_press" || law=="secret_ballots") return educated ? 2 : worker ? 1 : landed ? -1 : 0;
	if(law=="no_meeting" || law=="state_press" || law=="underground_parties") return landed ? 1 : educated ? -2 : worker ? -1 : 0;
	if(law=="none_voting" || law=="landed_voting" || law=="party_appointed") return landed ? 2 : worker || farm ? -1 : 0;
	if(law=="universal_voting" || law=="universal_weighted_voting" || law=="population_equal_weight") return landed ? -2 : worker || farm ? 2 : educated ? 1 : 0;
	if(law=="wealth_voting" || law=="wealth_weighted_voting") return employer ? 2 : worker ? -1 : 0;
	if(law=="no_trade_unions") return worker ? -2 : employer ? 2 : 0;
	if(law=="state_controlled") return worker ? -1 : employer ? 1 : 0;
	if(law=="non_socialist" || law=="all_trade_unions") return worker ? (law=="all_trade_unions" ? 2 : 1) : employer ? -1 : 0;
	if(law=="laissez_faire" || law=="free_trade") return employer ? 2 : worker ? -1 : 0;
	if(law=="state_capitalism" || law=="planned_economy") return employer ? -2 : civil ? 1 : 0;
	if(law=="jingoism" || law=="pro_military") return army ? 2 : 0;
	if(law=="pacifism" || law=="anti_military") return army ? -2 : 0;
	if(law.starts_with("yes_") && (law.find("foreign")!=std::string_view::npos || law.find("military")!=std::string_view::npos || law.find("army")!=std::string_view::npos || law.find("naval")!=std::string_view::npos)) return army ? 1 : 0;
	if(law=="no_work_hour_limit" || law=="no_minimum_wage" || law=="no_safety") return worker ? -1 : employer ? 1 : 0;
	if(law=="eight_hours" || law=="ten_hours") return worker ? 2 : employer ? -2 : 0;
	if(law.starts_with("low_") || law.starts_with("trinket_")) return worker || farm ? 1 : employer ? -1 : 0;
	if(law.starts_with("good_") || law.starts_with("acceptable_")) return worker || farm ? 2 : employer ? -2 : 0;
	return 0;
}
}
