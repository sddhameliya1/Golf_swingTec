from django.shortcuts import render, redirect
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from .forms import *
from api.models import *
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import Group
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import json
from django.utils.text import slugify
import uuid
import os
from django.template.loader import render_to_string
from django.db.models import Q
from django import template
from functools import reduce
from operator import or_
import hashlib
import csv
# Create your views here.
from api.helpers import search_filtered_query

register = template.Library() 

@register.filter(name='has_group') 
def has_group(user, group_name):
    group = Group.objects.filter(name=group_name)
    if group:
        group = group.first()
        return group in user.groups.all()
    else:
        return False

def login_view(request):
    if request.user.is_authenticated:
        return redirect(settings.DASHBOARD_URL)

    # form = AuthForm()
    if request.method == 'POST':
        form = AuthForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is None:
                user_queryset = User.objects.all().filter(email__iexact=username)
                if user_queryset:
                    username = user_queryset[0].username
                    user = authenticate(username=username, password=password)
                    if user is not None and user.groups.filter(name='admin_group').exists():
                        login(request, user)
                        return redirect('/management/admin/')
                else:
                    messages.error(request, 'Username OR Password is incorrect')
                    return render(request = request, template_name = "account/admin_login.html", context={"form":form})
            if user is not None and user.groups.filter(name='admin_group').exists():
                login(request, user)
                return redirect('/management/admin/')
            else:
                messages.error(request, 'Username OR Password is incorrect')
            return render(request = request, template_name = "account/admin_login.html", context={"form":form})
    else:
        form = AuthForm()
        return render(request = request, template_name = "account/admin_login.html", context={"form":form})

def logout_view(request):
	logout(request)
	return redirect('login')

@login_required()
def Index(request):
    return render(request, 'account/admin_index.html')

#============================================

@login_required()
def change_password_view(request):
    
    if request.method == 'POST':
        form = ChangePasswordForm(request.POST)
        if form.is_valid():
            current_password = form.cleaned_data['current_password']
            valid = request.user.check_password(current_password)
            if not valid:
                messages.error(request, 'Current password is incorrect!')
            else:
                new_password = form.cleaned_data['new_password']
                confirm_password = form.cleaned_data['confirm_password']
                if len(new_password) < 5:
                    messages.error(request, 'Password is too short!')
                    return render(request = request, template_name = "account/admin_change_password.html", context={"form":form})
                if new_password == confirm_password:
                    try:
                        user = User.objects.get(pk=request.user.id)
                        user.set_password(new_password)
                        user.save()
                        update_session_auth_hash(request, user)
                        messages.success(request, 'Change password successful!')
                        # return redirect('/')
                        render(request = request, template_name = "account/admin_change_password.html", context={"form":form})
                    except:
                        pass
                else:
                    messages.error(request, 'Confirm password is incorrect!')
            return render(request = request, template_name = "account/admin_change_password.html", context={"form":form})
    else:
        form = ChangePasswordForm()
        return render(request = request, template_name = "account/admin_change_password.html", context={"form":form})

@login_required()
def update_profile_view(request):
    try:    
        user = User.objects.get(pk=request.user.id)
        initial_dict = { 
            "email" : user.email, 
            "username" : user.username,
            "firstname" : user.first_name,
            "lastname": user.last_name
        }
        form = Admin_UpdateProfileForm(initial=initial_dict)
        if request.method == 'POST':
            form = Admin_UpdateProfileForm(request.POST)
            if form.is_valid():
                firstname = form.cleaned_data['firstname']
                lastname = form.cleaned_data['lastname']
                try:
                    user.first_name = firstname
                    user.last_name = lastname
                    user.save()
                    messages.success(request, 'Save successful!')
                    initial_dict = { 
                        "email" : user.email, 
                        "username" : user.username,
                        "firstname" : user.first_name,
                        "lastname": user.last_name
                    }
                    form = Admin_UpdateProfileForm(initial=initial_dict)
                    render(request = request, template_name = "account/admin_update_profile.html", context={"form":form})
                except:
                    messages.error(request, 'An error occurred while saving!')       
        return render(request = request, template_name = "account/admin_update_profile.html", context={"form":form})
    except:
        return redirect('/')

#============================================

@login_required()
def list_user_view(request):
    try:
        user_list = User.objects.exclude(pk = request.user.id).exclude(is_superuser = True).exclude(groups__name='admin_group').order_by('id')
        if len(user_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(user_list, settings.PAGINATION_USER)
            try:
                users = paginator.page(page)
            except PageNotAnInteger:
                users = paginator.page(1)
            except EmptyPage:
                users = paginator.page(paginator.num_pages)
            except:
                pass
        is_getCoach = is_getMember = True
        return render(request = request, template_name = "users/list_user.html", context={'users': users, 'is_getCoach':is_getCoach, 'is_getMember':is_getMember})
    except:
        return render(request = request, template_name = "users/list_user.html")

@login_required()
def profile_user_view(request, id):
    try:
        profile = Profile.objects.get(user_id=id)
        check = profile.user.groups.filter(name='member_group').exists()
        if request.method == 'POST' and 'btn_save_profile' in request.POST:
            form_upgrade = Upgrade_Form(initial={"is_coach":not(check)})
            form = Update_UserForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    profile.user.first_name = form.cleaned_data['firstname']
                    profile.user.last_name = form.cleaned_data['lastname']
                    country = form.cleaned_data['country']
                    profile.country_id = Country.objects.get(name=country)
                    profile.state = form.cleaned_data['state']
                    profile.post_code = form.cleaned_data['postcode']
                    profile.city = form.cleaned_data['city']
                    profile.address = form.cleaned_data['address']
                    if len(form.cleaned_data['birthday']) > 0:
                        profile.birthday = form.cleaned_data['birthday']
                    else:
                        profile.birthday = None
                    profile.gender = form.cleaned_data['gender']
                    profile.phone = form.cleaned_data['phone']
                    profile.user.is_active = form.cleaned_data['is_active']
                    profile.save()
                    profile.user.save()
                    messages.success(request, 'Save successful!')
                    # initial_dict = { 
                    #     "email" : profile.user.email, 
                    #     "username" : profile.user.username,
                    #     "firstname" : profile.user.first_name,
                    #     "lastname" : profile.user.last_name, 
                    #     "country" : profile.country_id,
                    #     "state" : profile.state,
                    #     "postcode" : profile.post_code,
                    #     "city" : profile.city, 
                    #     "address" : profile.address,
                    #     "birthday" : profile.birthday,
                    #     "gender" : profile.gender,
                    #     "phone" : profile.phone, 
                    #     "is_active" : profile.user.is_active, 
                    # }
                    # form = Update_UserForm(initial=initial_dict)
                    # return render(request = request, template_name = "users/profile_user.html", context={"profile":profile, "form":form, "form_upgrade":form_upgrade, "check":check})
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!')  
                # return redirect('/management/list-user/')
            else:
                messages.error(request, 'An error occurred while saving!')
                # form_upgrade = Upgrade_Form(initial={"is_coach":not(check)})
                # if profile.user.groups.filter(name='coach_group').exists():
                #     list_studen_of_coach = StudentsOfCoach.objects.filter(coach=id).count()
                # else:
                #     list_studen_of_coach = StudentsOfCoach.objects.filter(member=id)
                # return render(request = request, template_name = "users/profile_user.html", context={"profile":profile, "form":form, "form_upgrade":form_upgrade, "check":check, "list_studen_of_coach":list_studen_of_coach})
        if request.method == 'POST' and 'btn_empowerment' in request.POST:
            form = Update_UserForm(request.POST, request.FILES)
            form_upgrade = Upgrade_Form(request.POST, request.FILES)
            if form_upgrade.is_valid():
                is_coach = form_upgrade.cleaned_data['is_coach']
                coach_group = Group.objects.get(name=settings.GROUP_NAME['COACH'])
                member_group = Group.objects.get(name=settings.GROUP_NAME['MEMBER'])
                if is_coach and check:
                    coach_group.user_set.add(profile.user)
                    member_group.user_set.remove(profile.user)
                    messages.info(request, 'Upgrade Success!') 
                elif not(is_coach and check):
                    coach_group.user_set.remove(profile.user)
                    member_group.user_set.add(profile.user)
                    messages.info(request, 'Success!')
            initial_dict = { 
                "email" : profile.user.email, 
                "username" : profile.user.username,
                "firstname" : profile.user.first_name,
                "lastname" : profile.user.last_name, 
                "is_active" : profile.user.is_active,
                "country" : profile.country_id,
                "state" : profile.state,
                "postcode" : profile.post_code,
                "city" : profile.city,
                "address" : profile.address,
                "birthday" : profile.birthday,
                "gender" : profile.gender,
                "phone" : profile.phone, 
            }
            form = Update_UserForm(initial=initial_dict)
            # return render(request = request, template_name = "profile_user.html", context={"form":form_empowerment})
        if request.method == 'GET':
            form_upgrade = Upgrade_Form(initial={"is_coach":not(check)})
            initial_dict = { 
                "email" : profile.user.email, 
                "username" : profile.user.username,
                "firstname" : profile.user.first_name,
                "lastname" : profile.user.last_name, 
                "is_active" : profile.user.is_active,
                "country" : profile.country_id,
                "state" : profile.state,
                "postcode" : profile.post_code,
                "city" : profile.city,
                "address" : profile.address,
                "birthday" : profile.birthday,
                "gender" : profile.gender,
                "phone" : profile.phone, 
            }
            form = Update_UserForm(initial=initial_dict)
        if profile.user.groups.filter(name='coach_group').exists():
            list_studen_of_coach = StudentsOfCoach.objects.filter(coach=id)
        else:
            list_studen_of_coach = StudentsOfCoach.objects.filter(member=id)
        return render(request = request, template_name = "users/profile_user.html", context={"profile":profile, "form":form, "form_upgrade":form_upgrade, "check":check, "list_studen_of_coach":list_studen_of_coach})
    except Exception as e:
        print(e)
        return redirect('/management/list-user/')

@login_required()
def delete_user_view(request, id):
    try:
        u = User.objects.get(id = id)
        u.delete()
        messages.success(request, "The user " + u.username +  " is deleted!")    
    except Exception as e:
        print(e) 
        messages.error(request, "Error!")    
        # pass
    return redirect('/management/list-user/')

@login_required()
def search_user_view(request):
    try:
        search_query = request.GET.get('q', None).strip()
        url = request.get_full_path()
        parameter = url.split('?')[-1].split('&')
        parameter = parameter[0]
        user_list = User.objects.filter(Q(email__contains = search_query)|Q(first_name__contains = search_query)|Q(last_name__contains = search_query)).exclude(groups__name='admin_group')
        if len(user_list) > 0:
            page = request.GET.get('page', 1)
            # paginator = Paginator(user_list, 5)
            paginator = Paginator(user_list, settings.PAGINATION_USER)
            try:
                users = paginator.page(page)
            except PageNotAnInteger:
                users = paginator.page(1)
            except EmptyPage:
                users = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "users/list_user.html", context={'users': users, 'search_query':search_query, 'parameter': parameter})
    except:
        return render(request = request, template_name = "users/list_user.html", context={'search_query':search_query})

@login_required()
def filter_user_view(request):
    try:
        is_getCoach = request.GET.get('coach', None)
        is_getMember = request.GET.get('member', None)
        url = request.get_full_path()
        xx = url.split('?')[-1].split('&')
        if is_getCoach == 'on' and is_getMember == 'on':
            return redirect('/management/list-user/')
        elif is_getCoach == None and is_getMember == 'on':
            user_list = User.objects.exclude(pk = request.user.id).exclude(is_superuser = True).exclude(groups__name='admin_group').exclude(groups__name='coach_group').order_by('-id')
        elif is_getCoach == 'on' and is_getMember == None:
            user_list = User.objects.exclude(pk = request.user.id).exclude(is_superuser = True).exclude(groups__name='admin_group').exclude(groups__name='member_group').order_by('-id')
        else:
            user_list = []
        if len(user_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(user_list, 5)
            try:
                users = paginator.page(page)
            except PageNotAnInteger:
                users = paginator.page(1)
            except EmptyPage:
                users = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "users/list_user.html", context={'users': users, 'is_getCoach':is_getCoach, 'is_getMember':is_getMember, 'parameter':xx[0]})
    except:
        return render(request = request, template_name = "users/list_user.html")

@csrf_exempt
@login_required
def call_list_student_popup(request):
    id = request.POST.get('id', None)
    pa = request.POST.get('pa', None)
    list_student = StudentsOfCoach.objects.filter(coach=id)
    item = []
    url = request.get_full_path()
    if len(list_student) > 0:
        page = request.GET.get('page', 1)
        paginator = Paginator(list_student, 5)
        # items = paginator.page(2)
        try:
            items = paginator.page(pa)
        except PageNotAnInteger:
            items = paginator.page(1)
        except EmptyPage:
            items = paginator.page(paginator.num_pages)
        except:
            pass

        # return render(request = request, template_name = "memberships/list_practice.html", context={'items': items})
    html = render_to_string(request = request, template_name = 'users/_user_popup.html', context = {'users' : items, 'parameter':url, 'id':id})
    return HttpResponse(html)

#=============================================

@login_required()
def list_practice_membership_view(request):
    try:
        list_practice_membership = PracticeMembership.objects.all()
        if len(list_practice_membership) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_practice_membership, settings.PAGINATION_MEMBERSHIP)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "memberships/list_practice.html", context={'items': items})
    except:
        return render(request = request, template_name = "memberships/list_practice.html")

@login_required()
def update_practice_membership_view(request, id):
    try:
        item = PracticeMembership.objects.get(id = id)
        initial_dict = { 
            "title" : item.title, 
            "subtitle" : item.subtitle,
            "price" : item.price,
            "price_off" : item.price_off, 
            "number_of_days" : item.number_of_days,
        }
        form = Membership(initial=initial_dict)
        if request.method == 'POST' and 'btn_save_profile' in request.POST:
            form = Membership(request.POST)
            if form.is_valid():
                title = form.cleaned_data['title']
                subtitle = form.cleaned_data['subtitle']
                price = form.cleaned_data['price']
                price_off = form.cleaned_data['price_off']
                number_of_days = form.cleaned_data['number_of_days']
                try:
                    item.title = title
                    item.subtitle = subtitle
                    item.price = price   
                    item.price_off = price_off
                    item.number_of_days = number_of_days
                    item.save()
                    messages.success(request, 'Save successful!')
                    initial_dict = { 
                        "title" : item.title, 
                        "subtitle" : item.subtitle,
                        "price" : item.price,
                        "price_off" : item.price_off, 
                        "number_of_days" : item.number_of_days,
                    }
                    form = Membership(initial=initial_dict)
                    return render(request = request, template_name = "memberships/update_practice.html", context={"item":item, "form":form})
                except:
                    messages.error(request, 'An error occurred while saving!') 
            else:
                messages.error(request, 'An error occurred while saving!') 
        return render(request = request, template_name = "memberships/update_practice.html", context={"item":item, "form":form})
    except Exception as e:
        print(e)
        return redirect('/management/update-practice-membership/')

@login_required()
def add_practice_membership_view(request):
    try:
        form = Membership()
        if request.method == 'POST' and 'btn_save_profile' in request.POST:
            form = Membership(request.POST)
            if form.is_valid():
                title = form.cleaned_data['title']
                subtitle = form.cleaned_data['subtitle']
                price = form.cleaned_data['price']
                price_off = form.cleaned_data['price_off']
                number_of_days = form.cleaned_data['number_of_days']
                try:
                    p = PracticeMembership(title=title,subtitle=subtitle,price=price,price_off=price_off,number_of_days=number_of_days)
                    p.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-practice-membership/')
                except:
                    messages.error(request, 'An error occurred while saving!') 
        return render(request = request, template_name = "memberships/add_practice.html", context={"form":form})
    except Exception as e:
        print(e)
        return redirect('/management/list-practice-membership/')

@login_required()
def delete_practice_membership_view(request, id):
    try:
        p = PracticeMembership.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-practice-membership/')

"""
@login_required()
def search_practice_membership_view(request):
    try:
        search_query = request.GET.get('q', "")
        search_type = request.GET.get('type', "")
        start_val = request.GET.get('start_val', "")
        end_val = request.GET.get('end_val', "")
        if search_type == "1" :
            item_list = PracticeMembership.objects.filter(title__contains = search_query.strip())
        if search_type == "2":
            start_val = float(start_val)
            end_val = float(end_val)
            item_list = PracticeMembership.objects.filter(price__gte = start_val).filter(price__lte = end_val)
        if search_type == "3" :
            start_val = float(start_val)
            end_val = float(end_val)
            item_list = PracticeMembership.objects.filter(price_off__gte = start_val).filter(price_off__lte = end_val)
        if search_type == "4" :
            start_val = float(start_val)
            end_val = float(end_val)
            item_list = PracticeMembership.objects.filter(number_of_days__gte = start_val).filter(number_of_days__lte = end_val)
        if len(item_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(item_list, 5)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except Exception as ee: 
                print(ee)
                pass
        return render(request = request, template_name = "memberships/list_practice.html", context={'items': items, 'search_query':search_query, 'search_type':search_type, 'start_val':start_val, 'end_val':end_val})
    except Exception as e:
        print(e)
        return render(request = request, template_name = "memberships/list_practice.html", context={'search_query':search_query, 'search_type':search_type, 'start_val':start_val, 'end_val':end_val})
"""

#============================================

@login_required()
def list_lesson_membership_view(request):
    try:
        list_lesson_membership = LessonMembership.objects.all()
        if len(list_lesson_membership) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_lesson_membership, settings.PAGINATION_MEMBERSHIP)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "memberships/list_lesson.html", context={'items': items})
    except:
        return render(request = request, template_name = "memberships/list_lesson.html")

@login_required()
def update_lesson_membership_view(request, id):
    try:
        item = LessonMembership.objects.get(id = id)
        initial_dict = { 
            "title" : item.title, 
            "subtitle" : item.subtitle,
            "price" : item.price,
            "price_off" : item.price_off, 
            "number_of_days" : item.number_of_days,
        }
        form = Membership(initial=initial_dict)
        if request.method == 'POST' and 'btn_save_profile' in request.POST:
            form = Membership(request.POST)
            if form.is_valid():
                title = form.cleaned_data['title']
                subtitle = form.cleaned_data['subtitle']
                price = form.cleaned_data['price']
                price_off = form.cleaned_data['price_off']
                number_of_days = form.cleaned_data['number_of_days']
                try:
                    item.title = title
                    item.subtitle = subtitle
                    item.price = price   
                    item.price_off = price_off
                    item.number_of_days = number_of_days
                    item.save()
                    messages.success(request, 'Save successful!')
                    initial_dict = { 
                        "title" : item.title, 
                        "subtitle" : item.subtitle,
                        "price" : item.price,
                        "price_off" : item.price_off, 
                        "number_of_days" : item.number_of_days,
                    }
                    form = Membership(initial=initial_dict)
                    return render(request = request, template_name = "memberships/update_lesson.html", context={"item":item, "form":form})
                except:
                    messages.error(request, 'An error occurred while saving!') 
            else:
                messages.error(request, 'An error occurred while saving!') 
        return render(request = request, template_name = "memberships/update_lesson.html", context={"item":item, "form":form})
    except Exception as e:
        print(e)
        return redirect('/management/update-lesson-membership/')

@login_required()
def add_lesson_membership_view(request):
    try:
        form = Membership()
        if request.method == 'POST' and 'btn_save_profile' in request.POST:
            form = Membership(request.POST)
            if form.is_valid():
                title = form.cleaned_data['title']
                subtitle = form.cleaned_data['subtitle']
                price = form.cleaned_data['price']
                price_off = form.cleaned_data['price_off']
                number_of_days = form.cleaned_data['number_of_days']
                try:
                    p = LessonMembership(title=title,subtitle=subtitle,price=price,price_off=price_off,number_of_days=number_of_days)
                    p.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-lesson-membership/')
                except:
                    messages.error(request, 'An error occurred while saving!') 
        return render(request = request, template_name = "memberships/add_lesson.html", context={"form":form})
    except Exception as e:
        print(e)
        return redirect('/management/list-lesson-membership/')

@login_required()
def delete_lesson_membership_view(request, id):
    try:
        p = LessonMembership.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-lesson-membership/')

#============================================PAGINATION_VIDEO_COURSE_PAYMENT_LOG

@login_required()
def list_payment_log_view(request):
    try:
        list_payment= PaymentLog.objects.all()
        if len(list_payment) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_payment, settings.PAGINATION_PAYMENT_LOG)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "payment_log/list_payment.html", context={'items': items})
    except:
        return render(request = request, template_name = "payment_log/list_payment.html")

@login_required()
def detail_payment_log_view(request, id):
    try:
        item = PaymentLog.objects.get(id = id)
        paypal_log = item.paypal_log
        paypal_log_json = json.loads(paypal_log) 
        print((paypal_log_json['orderID']))
        return render(request = request, template_name = "payment_log/detail_payment.html", context={"item":item, "paypal_log":paypal_log_json})
    except Exception as e:
        print(e)
        return redirect('/management/list-payment/')

@login_required()
def search_payment_log_view(request):
    try:
        search_query = request.GET.get('q', "")
        payment_list = PaymentLog.objects.filter(user_id__email__contains = search_query)
        if len(payment_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(payment_list, settings.PAGINATION_PAYMENT_LOG)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except Exception as ee: 
                print(ee)
                pass
        return render(request = request, template_name = "payment_log/list_payment.html", context={'items': items, 'search_query':search_query})
    except Exception as e:
        print(e)
        return render(request = request, template_name = "payment_log/list_payment.html", context={'search_query':search_query})

def change_data(payment):
    data = []
    data.append(payment.pk)
    data.append(payment.user_id.first_name + ' ' + payment.user_id.last_name)
    data.append(payment.user_id.email)
    try:
        paypal_log_status_json = json.loads(payment.paypal_log_status) 
        price = paypal_log_status_json['billing_info']['last_payment']['amount']['value']
    except Exception as e:
        print("Exception decode string to json: ", e)
        price = 0
    data.append(price)
    data.append(payment.ended_at)
    return data

@login_required()
def export_payment_log_view(request):
    # Create the HttpResponse object with the appropriate CSV header.
    # response = HttpResponse(
    #     content_type='text/csv',
    #     headers={'Content-Disposition': 'attachment; filename="paymentlog.csv"'},
    # )
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment;filename=paymentlog.csv'
    
    writer = csv.writer(response)
    
    title = ['id', 'Name', 'Email', 'Price', 'Expiry date']
    writer.writerow(title)

    queryset = PaymentLog.objects.filter(paid=True)
    for index, value in enumerate(queryset):
        data = change_data(value)
        writer.writerow(data)
        data.clear()
    return response

#============================================

@login_required()
def list_category_view(request):
    try:
        list_category= Category.objects.all()
        if len(list_category) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_category, settings.PAGINATION_PAYMENT_LOG)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except Exception as e:
                print(e)
                pass
        return render(request = request, template_name = "category/list_category.html", context={'items': items})
    except:
        return render(request = request, template_name = "category/list_category.html")

@login_required()
def add_category_view(request):
    try:
        if request.method == 'POST':
            form = CategoryForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    form.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-category-video/')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
        else:
            form = CategoryForm()    
        return render(request = request, template_name = "category/add_category.html", context={"form":form})
    except Exception as e:
        print(e)
        messages.error(request, 'An error occurred while saving!') 
        return redirect('/management/list-category-video/')  

@login_required()
def update_category_view(request, id):
    try:
        item = Category.objects.get(id = id)
        if request.method == 'POST' and 'btn_update_profile' in request.POST:
            form = UpdateCategoryForm(request.POST, request.FILES, instance = item)
            if form.is_valid():
                form.save()
                # context = {
                #     'item':form.instance,
                #     'form':form,
                # }
                messages.success(request, 'Save successful!')
                # return render(request = request, template_name = "category/update_category.html", context=context)
            else:
                messages.error(request, 'An error occurred while saving!') 
        if request.method == 'POST' and 'btn_add' in request.POST:
            list_id_video = request.POST.getlist("selectfrom")
            try:
                for id_video in list_id_video:
                    video = Video.objects.get(id=id_video)
                    category_video = CategoryVideo(category=item, video=video)
                    category_video.save()
                messages.info(request, 'Save successful!')
            except Exception as e:
                messages.error(request, 'An error occurred while saving!') 
        if request.method == 'POST' and 'btn_remove' in request.POST:
            list_id_video = request.POST.getlist("selectto")
            try:
                for id_video in list_id_video:
                    video = Video.objects.get(id=id_video)
                    Video.categories.through.objects.filter(category=item, video=video).delete()
                messages.info(request, 'Save successful!')
            except Exception as e:
                messages.warning(request, 'An error occurred while saving!') 
        # common_tags = item.tags.most_common()
        list_video = Video.objects.all().exclude(categories=id)
        list_video_category = Video.objects.filter(categories=id)
        all_tags = item.tags.all()
        tags = ""
        for tag in all_tags:
            tags = tags + tag.name + ', '
        initial_dict = { 
            "name" : item.name, 
            "description" : item.description,
            "slug" : item.slug,
            "tags" : tags,
        }
        form = UpdateCategoryForm(initial=initial_dict)
        return render(request = request, template_name = "category/update_category.html", context={"item":item, "form":form, "list_video" : list_video, "list_video_category" : list_video_category})
    except Exception as e:
        messages.error(request, 'An error occurred while saving!') 
        print("errror", e)
        return redirect('/management/list-category-video/')  

@login_required()
def delete_category_view(request, id):
    try:
        p = Category.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.name +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-category-video/')

@login_required()
def search_category_view(request):
    try:
        search_query = request.GET.get('q', "")
        category_list = Category.objects.filter(name__contains = search_query)
        if len(category_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(category_list, settings.PAGINATION_PAYMENT_LOG)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except Exception as ee: 
                print(ee)
                pass
            return render(request = request, template_name = "category/list_category.html", context={'items': items, 'search_query':search_query})
        return render(request = request, template_name = "category/list_category.html", context={'search_query':search_query}) 
    except Exception as e:
        print(e)
        print("error")
        return render(request = request, template_name = "category/list_category.html", context={'search_query':search_query})

#============================================

@login_required()
def list_video_view(request):
    try:
        items = {}
        list_video= Video.objects.all().order_by('-id')
        print("list_video_view: ", list_video)
        if list_video.count() > 0:
            print("list_video_view_len: ", list_video)
            page = request.GET.get('page', 1)
            paginator = Paginator(list_video, settings.PAGINATION_VIDEO)
            try:
                items = paginator.page(page)
                print("list_video_view_try: ", items)
            except PageNotAnInteger:
                items = paginator.page(1)
                print("list_video_view_PageNotAnInteger: ", items)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
                print("list_video_view_EmptyPage: ", items)
            except:
                print("list_video_view_All")
                pass
        return render(request = request, template_name = "video/list_video.html", context={'items': items})
    except Exception as error:
        print("list_video_view_Last: ", error)
        return render(request = request, template_name = "video/list_video.html")

@login_required()
def list_video_ckeditor_view(request):
    form = SearchFormCkeditor()
    items = {}
    list_video= Video.objects.all().order_by('-created_at')
    
    q_search = request.GET.get('q', '')
    if len(q_search) > 0 :
        filtered_query = search_filtered_query(q_search)
        conds = []
        if filtered_query:
            for r in filtered_query:
                conds.append((
                    Q(created_by__first_name__icontains=r) | 
                    Q(created_by__last_name__icontains=r) | 
                    Q(created_by__email__icontains=r) | 
                    Q(title__icontains=r)
                ))
        if conds:
            query = conds.pop()
            for qrow in conds: query &= qrow
            list_video = list_video.filter(query)
        
            
    if list_video.count() > 0:
        page = request.GET.get('page', 1)
        paginator = Paginator(list_video, settings.PAGINATION_VIDEO)
        try:
            items = paginator.page(page)
        except PageNotAnInteger:
            items = paginator.page(1)
        except EmptyPage:
            items = paginator.page(paginator.num_pages)
        except:
            pass
    return render(request = request, template_name = "video/ckeditor_video.html", context={
        'files': items, 
        'form':form,
    })

@login_required()
def add_video_view(request):
    try:
        if request.method == 'POST':
            form = VideoForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    print("Before")
                    video = form.save()
                    print("After")
                    selected_values = request.POST.getlist('add_category')
                    for select in selected_values:
                        category = Category.objects.get(id=select)
                        category_video = CategoryVideo(category=category, video=video)
                        category_video.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-video/')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
            else:
                print("add_video_view:", str(form.errors))        
        form = VideoForm()    
        list_category = Category.objects.all()
        return render(request = request, template_name = "video/add_video.html", context={"form":form, 'list_category':list_category})
    except Exception as e:
        print(e)
        # messages.error(request, 'An error occurred while saving!') 
        return redirect('/management/list-video/')  

@login_required()
def update_video_view(request, id):
    try:
        item = Video.objects.get(id = id)
        # common_tags = item.tags.most_common()
        if request.method == 'POST'and 'btn_save_video' in request.POST:
            form = UpdateVideoForm(request.POST, request.FILES, instance = item)
            if form.is_valid():
                form.save()
                # context = {
                #     'item':form.instance,
                #     'form':form,
                # }
                messages.success(request, 'Save successful!')
                # return render(request = request, template_name = "video/update_video.html", context=context)
            else:
                messages.error(request, 'An error occurred while saving!') 
        if request.method == 'POST' and 'btn_add' in request.POST:
            list_id_category = request.POST.getlist("selectfrom")
            try:
                for id_video in list_id_category:
                    category = Category.objects.get(id=id_video)
                    category_video = CategoryVideo(category=category, video=item)
                    category_video.save()
                messages.info(request, 'Save successful!')
            except Exception as e:
                messages.error(request, 'An error occurred while saving!') 
        if request.method == 'POST' and 'btn_remove' in request.POST:
            list_id_category = request.POST.getlist("selectto")
            try:
                for id_video in list_id_category:
                    category = Category.objects.get(id=id_video)
                    Category.videos.through.objects.filter(category=category, video=item).delete()
                messages.info(request, 'Save successful!')
            except Exception as e:
                messages.warning(request, 'An error occurred while saving!') 

        list_category = Category.objects.all().exclude(video=id)
        list_video_category = Category.objects.filter(video=id)
        all_tags = item.tags.all()
        tags = ""
        for tag in all_tags:
            tags = tags + tag.name + ', '
        initial_dict = {
            "title" : item.title, 
            "description" : item.description,
            "slug" : item.slug,
            "tags" : tags,
            "is_display" : item.is_display,
            "created_at" : item.created_at,
            "updated_at" : item.updated_at,
            "published_at" : item.published_at,
        }
        form = UpdateVideoForm(initial=initial_dict)
        return render(request = request, template_name = "video/update_video.html", context={"item":item, "form":form, 'list_category':list_category, 'list_video_category':list_video_category})
    except Exception as e:
        # messages.error(request, 'An error occurred!') 
        print(e)
        return redirect('/management/list-video/')  

@login_required()
def delete_video_view(request, id):
    try:
        p = Video.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-video/')

@login_required()
def search_video_view(request):
    try:
        search_query = request.GET.get('q', "")
        list_tag = search_query.split(' ')
        converted_list = []
        for element in list_tag:
            converted_list.append(element.strip())
        video_list = Video.objects.all().order_by('-id')
        if search_query and len(search_query) > 0:
            video_list = video_list.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                reduce(or_, (Q(tags__name__icontains=tag) for tag in converted_list)) |
                Q(categories__name__icontains=search_query)
            ).distinct()
        url = request.get_full_path()
        parameter = url.split('?')[-1].split('&')
        parameter = parameter[0]
        if len(video_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(video_list, settings.PAGINATION_VIDEO)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except Exception as ee: 
                print(ee)
                pass
            # print(search_query)
            return render(request = request, template_name = "video/list_video.html", context={'items': items, 'search_query':search_query, 'parameter': parameter})
        return render(request = request, template_name = "video/list_video.html", context={'search_query':search_query, 'parameter': parameter}) 
    except Exception as e:
        print(e)
        print("error")
        return render(request = request, template_name = "video/list_video.html", context={'search_query':search_query})

#============================================

def handle_404_view(request, exception):
    if request.path == '/':
        return redirect('/', permanent=True)     
    return render(request = request, template_name = "404.html", status=404)

#============================================

@login_required()
def list_images_library_view(request):
    try:
        list_image= ImageLibrary.objects.all().order_by('-id')
        if len(list_image) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_image, settings.PAGINATION_IMAGE_LIBRARY)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "images_lib/list_image.html", context={'items': items})
    except:
        return render(request = request, template_name = "images_lib/list_image.html")    

@login_required()
def add_images_library_view(request):
    try:
        if request.method == 'POST':
            form = ImageLibraryForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    user = request.user
                    title = form.cleaned_data['title']
                    image = form.cleaned_data['image']
                    img_lib = ImageLibrary(user_id=user, title=title, image=image)
                    img_lib.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-images-library/')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
        else:
            form = ImageLibraryForm()    
        return render(request = request, template_name = "images_lib/add_image.html", context={"form":form})
    except Exception as e:
        print(e)
        return redirect('/management/list-images-library/') 

@login_required()
def update_images_library_view(request, id):
    try:
        item = ImageLibrary.objects.get(id = id)
        if request.method == 'POST':
            form = ImageLibraryUpdateForm(request.POST, request.FILES)
            if form.is_valid():
                if form.cleaned_data['image']:
                    image = form.cleaned_data['image']
                    item.title = form.cleaned_data['title']
                    item.image = form.cleaned_data['image']
                    item.save()
                else: 
                    item.title = form.cleaned_data['title']
                    item.save()
                messages.success(request, 'Save successful!')
            else:
                messages.error(request, 'An error occurred while saving!') 
        form = ImageLibraryUpdateForm()
        form.fields["title"].initial  = item.title
        return render(request = request, template_name = "images_lib/update_image.html", context={"item":item, "form":form})
    except Exception as e:
        # messages.error(request, 'An error occurred!') 
        print(e)
        return redirect('/management/list-images-library/')  

@login_required()
def delete_images_library_view(request, id):
    try:
        p = ImageLibrary.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-images-library/')

@csrf_exempt
@login_required
def call_image_popup(request):
    id = request.POST.get('id', None)
    id = int(id) - 1
    imageLibrary = ImageLibrary.objects.all().order_by('-id')
    html = render_to_string('images_lib/_image_popup.html', context = {'imageLibrary' : imageLibrary, 'id' : id})
    return HttpResponse(html)

#============================================

@login_required()
def list_lesson_view(request):
    try:
        list_lesson = Lesson.objects.all().order_by('-id')
        if len(list_lesson) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_lesson, settings.PAGINATION_LESSON)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "lesson/list_lesson.html", context={'items': items})
    except:
        return render(request = request, template_name = "lesson/list_lesson.html") 

@login_required()
def add_lesson_view(request):
    try:
        if request.method == 'POST':
            form = LessonForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    lesson = form.save(commit=False)
                    lesson.user_id_id = request.user.id
                    lesson.save()
                    form.save_m2m()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-lesson/')
                except:
                    messages.error(request, 'An error occurred while saving!') 
        else:
            form = LessonForm()    
        return render(request = request, template_name = "lesson/add_lesson.html", context={"form":form})
    except:
        return redirect('/management/list-lesson/')  

@login_required()
def update_lesson_view(request, id):
    try:
        if request.method == 'POST':
            instance = Lesson.objects.get(id=id)
            form = LessonForm(request.POST, request.FILES, instance=instance)
            if form.is_valid():
                try:
                    form.save()
                    messages.success(request, 'Save successful!')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
        item = Lesson.objects.get(pk=id)
        all_tags = item.tags.all()
        tags = ""
        for tag in all_tags:
            tags = tags + tag.name + ', '
        initial_dict = {
            "lesson_category_id" : item.lesson_category_id,
            "title" : item.title, 
            "subtitle" : item.subtitle, 
            "body" : item.body,
            "slug" : item.slug,
            "tags" : tags,
            "is_display" : item.is_display,
            "created_at" : item.created_at,
            "updated_at" : item.updated_at,
            "published_at" : item.published_at,
        }
        form = LessonForm(initial=initial_dict)    
        return render(request = request, template_name = "lesson/update_lesson.html", context={"form":form})
    except Exception as e:
        print(e)
        # messages.error(request, 'An error occurred while saving!') 
        return redirect('/management/list-lesson/')  

@login_required()
def delete_lesson_view(request, id):
    try:
        p = Lesson.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-lesson/')

@login_required()
def search_lesson_view(request):
    try:
        search_query = request.GET.get('q', "")
        list_tag = search_query.split(' ')
        converted_list = []
        for element in list_tag:
            converted_list.append(element.strip())
        lesson_list = Lesson.objects.all().order_by('-id')
        if search_query and len(search_query) > 0:
            lesson_list = lesson_list.filter(
                Q(title__icontains=search_query) |
                reduce(or_, (Q(tags__name__icontains=tag) for tag in converted_list))
            ).distinct()
        url = request.get_full_path()
        parameter = url.split('?')[-1].split('&')
        parameter = parameter[0]
        if len(lesson_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(lesson_list, settings.PAGINATION_VIDEO)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except Exception as ee: 
                print(ee)
                pass
            # print(search_query)
            return render(request = request, template_name = "lesson/list_lesson.html", context={'items': items, 'search_query':search_query, 'parameter': parameter})
        return render(request = request, template_name = "lesson/list_lesson.html", context={'search_query':search_query, 'parameter': parameter}) 
    except Exception as e:
        print(e)
        print("error")
        return render(request = request, template_name = "lesson/list_lesson.html", context={'search_query':search_query})


#=================================================================

@login_required()
def list_exercise_library_view(request):
    try:
        list_excercise = ExerciseLibrary.objects.all().order_by('-id')
        if len(list_excercise) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_excercise, settings.PAGINATION_EXERCISE_LIBRARY)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "exercise_lib/list_exercise.html", context={'items': items})
    except:
        return render(request = request, template_name = "exercise_lib/list_exercise.html") 

@login_required()
def add_exercise_library_view(request):
    try:
        if request.method == 'POST':
            form = ExerciseLibraryForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    exercise = form.save(commit=False)
                    exercise.user_id = request.user.id
                    exercise.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-exercise/')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
        else:
            form = ExerciseLibraryForm()    
        return render(request = request, template_name = "exercise_lib/add_exercise.html", context={"form":form})
    except:
        return redirect('/management/list-exercise/')  

@login_required()
def update_exercise_library_view(request, id):
    try:
        if request.method == 'POST':
            instance = ExerciseLibrary.objects.get(id=id)
            form = ExerciseLibraryForm(request.POST, request.FILES, instance=instance)
            if form.is_valid():
                try:
                    form.save()
                    messages.success(request, 'Save successful!')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
        else:
            item = ExerciseLibrary.objects.get(pk=id)
            initial_dict = {
                "lesson_category" : item.lesson_category,
                "title" : item.title, 
                "subtitle" : item.subtitle, 
                "body" : item.body,
                "slug" : item.slug,
                "is_display" : item.is_display,
                "created_at" : item.created_at,
                "updated_at" : item.updated_at,
            }
            form = ExerciseLibraryForm(initial=initial_dict)    
        return render(request = request, template_name = "exercise_lib/update_exercise.html", context={"form":form})
    except:
        return redirect('/management/list-exercise/')  

@login_required()
def delete_exercise_library_view(request, id):
    try:
        p = ExerciseLibrary.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-exercise/')

#====================================================================

@login_required()
def list_seven_stage_swing_library_view(request):
    try:
        list_seven_stage_swing_library = SevenStageSwingLibrary.objects.all().order_by('-id')
        if len(list_seven_stage_swing_library) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(list_seven_stage_swing_library, settings.PAGINATION_SEVEN_STAGE)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except:
                pass
        return render(request = request, template_name = "seven_stage_swing_library/list_stage_swing.html", context={'items': items})
    except:
        return render(request = request, template_name = "seven_stage_swing_library/list_stage_swing.html") 

@login_required()
def add_seven_stage_swing_library_view(request):
    try:
        if request.method == 'POST':
            form = SevenStageSwingLibraryForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    form.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/list-stage-swing/')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
        else:
            form = SevenStageSwingLibraryForm()    
        return render(request = request, template_name = "seven_stage_swing_library/add_stage_swing.html", context={"form":form})
    except:
        return redirect('/management/list-stage-swing/') 

@login_required()
def update_seven_stage_swing_library_view(request, id):
    try:
        if request.method == 'POST':
            instance = SevenStageSwingLibrary.objects.get(id=id)
            form = SevenStageSwingLibraryForm(request.POST, request.FILES, instance=instance)
            if form.is_valid():
                try:
                    form.save()
                    messages.success(request, 'Save successful!')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
            else:
                messages.error(request, 'An error occurred while saving!') 
        else:
            item = SevenStageSwingLibrary.objects.get(pk=id)
            initial_dict = {
                "seven_stage_swing_category" : item.seven_stage_swing_category,
                "title" : item.title, 
                "subtitle" : item.subtitle, 
                "body" : item.body,
                "slug" : item.slug,
                "is_display" : item.is_display,
                "created_at" : item.created_at,
                "updated_at" : item.updated_at,
            }
            form = SevenStageSwingLibraryForm(initial=initial_dict)    
        return render(request = request, template_name = "seven_stage_swing_library/update_stage_swing.html", context={"form":form})
    except:
        return redirect('/management/list-stage-swing/')  

@login_required()
def deleter_seven_stage_swing_library_view(request, id):
    try:
        p = SevenStageSwingLibrary.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/list-stage-swing/')

# laulv ====================================================================

@login_required()
def video_course_list_payment_log_view(request):
    list_payment= PaymentLogVideoCourse.objects.select_related('user', 'video_course_price').all()
    page = request.GET.get('page', 1)
    paginator = Paginator(list_payment, settings.PAGINATION_VIDEO_COURSE_PAYMENT_LOG)
    try:
        items = paginator.page(page)
    except PageNotAnInteger:
        items = paginator.page(1)
    except EmptyPage:
        items = paginator.page(paginator.num_pages)
    except:
        pass
    return render(request = request, template_name = "payment_log/video_course_payment_history_list.html", context={'items': items})

@login_required()
def video_course_search_payment_log_view(request):
    search_query = request.GET.get('q', "")
    payment_list = PaymentLogVideoCourse.objects.select_related('user', 'video_course_price').filter(user__email__icontains = search_query)
    page = request.GET.get('page', 1)
    paginator = Paginator(payment_list, settings.PAGINATION_VIDEO_COURSE_PAYMENT_LOG)
    try:
        items = paginator.page(page)
    except PageNotAnInteger:
        items = paginator.page(1)
    except EmptyPage:
        items = paginator.page(paginator.num_pages)
    except Exception as ee: 
        print(ee)
        pass
    return render(request = request, template_name = "payment_log/video_course_payment_history_list.html", context={'items': items, 'search_query':search_query})

@login_required()
def video_course_detail_payment_log_view(request, id):
    try:
        item = PaymentLogVideoCourse.objects.get(id = id)
        paypal_log = item.paypal_log
        paypal_log_json = json.loads(paypal_log) 
        # print((paypal_log_json['orderID']))
        return render(request = request, template_name = "payment_log/video_course_detail_payment.html", context={"item":item, "paypal_log":paypal_log_json})
    except Exception as e:
        print(e)
        return redirect('/management/video-course-list-payment-log/')

@login_required()
def video_course_list_all_view(request):
    list_payment= VideoCourse.objects.all().order_by('-id')
    page = request.GET.get('page', 1)
    paginator = Paginator(list_payment, settings.PAGINATION_VIDEO_COURSE_PAYMENT_LOG)
    try:
        items = paginator.page(page)
    except PageNotAnInteger:
        items = paginator.page(1)
    except EmptyPage:
        items = paginator.page(paginator.num_pages)
    except:
        items = None
    return render(request = request, template_name = "video_course/video_course_list_all.html", context={'items': items})        

# laulv end 

# ================================================================================

@login_required()
def list_video_course_ckeditor_view(request):
    form = SearchFormCkeditor()
    list_video= VideoCourse.objects.all().order_by('-id')
    print(list_video)
    # if len(list_video) > 0:
    #     page = request.GET.get('page', 1)
    #     paginator = Paginator(list_video, settings.PAGINATION_VIDEO)
    #     try:
    #         items = paginator.page(page)
    #     except PageNotAnInteger:
    #         items = paginator.page(1)
    #     except EmptyPage:
    #         items = paginator.page(paginator.num_pages)
    #     except:
    #         pass
    return render(request = request, template_name = "video_course/ckeditor_video_course.html", context={'files': list_video, 'form':form})

@login_required()
def add_video_course_view(request):
    try:
        if request.method == 'POST':
            form = VideoCourseForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    video = form.save(commit=False)
                    video.last_modified = request.POST.get('lastModify', None)
                    video.size = request.POST.get('size', None)
                    video.save()
                    messages.success(request, 'Create successful!')
                    return redirect('/management/video-course-list-all/')
                except Exception as e:
                    print(e)
                    messages.error(request, 'An error occurred while saving!') 
            else:
                return render(request = request, template_name = "video_course/add_video_course.html", context={"form":form})       
        form = VideoCourseForm()    
        
        return render(request = request, template_name = "video_course/add_video_course.html", context={"form":form})
    except Exception as e:
        print(e)
        # messages.error(request, 'An error occurred while saving!') 
        return redirect('/management/video-course-list-all/')  

@login_required()
def update_video_course_view(request, id):
    # try:
    item = VideoCourse.objects.get(id = id)
    instan = item
    if request.method == 'POST'and 'btn_save_video' in request.POST:
        form = VideoCourseForm(request.POST, request.FILES, instance = item)
        if form.is_valid():
            last_modified = request.POST.get('lastModify', None)
            size = request.POST.get('size', None)
            if len(last_modified) == 0:  
                last_modified = instan.last_modified
            if len(size) == 0:
                size = instan.size
            if instan.last_modified == last_modified and instan.size == size:
                video = form.save(commit=False)
                video.save(do_conversion=False)
            else:
                video = form.save(commit=False)
                video.last_modified = last_modified
                video.size = size
                video.save()
            messages.success(request, 'Save successful!')
            # return render(request = request, template_name = "video_course/update_video_course.html", context=context)
        else:
            return render(request = request, template_name = "video_course/update_video_course.html", context={"item":item, "form":form})       

    form = VideoCourseForm(instance = item)
    return render(request = request, template_name = "video_course/update_video_course.html", context={"item":item, "form":form})
    # except Exception as e:
    #     # messages.error(request, 'An error occurred!') 
    #     print(e)
    #     return redirect('/management/video-course-list-all/')  

@login_required()
def delete_video_course_view(request, id):
    try:
        p = VideoCourse.objects.get(id = id)
        p.delete()
        messages.success(request, '"' + p.title +  '" is deleted!')    
    except: 
        messages.error(request, "Error!")   
    return redirect('/management/video-course-list-all/')

@login_required()
def search_video_course_view(request):
    try:
        search_query = request.GET.get('q', "")
        list_tag = search_query.split(' ')
        converted_list = []
        for element in list_tag:
            converted_list.append(element.strip())
        video_list = Video.objects.all().order_by('-id')
        if search_query and len(search_query) > 0:
            video_list = video_list.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                reduce(or_, (Q(tags__name__icontains=tag) for tag in converted_list)) |
                Q(categories__name__icontains=search_query)
            ).distinct()
        url = request.get_full_path()
        parameter = url.split('?')[-1].split('&')
        parameter = parameter[0]
        if len(video_list) > 0:
            page = request.GET.get('page', 1)
            paginator = Paginator(video_list, settings.PAGINATION_VIDEO)
            try:
                items = paginator.page(page)
            except PageNotAnInteger:
                items = paginator.page(1)
            except EmptyPage:
                items = paginator.page(paginator.num_pages)
            except Exception as ee: 
                print(ee)
                pass
            # print(search_query)
            return render(request = request, template_name = "video/list_video.html", context={'items': items, 'search_query':search_query, 'parameter': parameter})
        return render(request = request, template_name = "video_course/list_video_course.html", context={'search_query':search_query, 'parameter': parameter}) 
    except Exception as e:
        print(e)
        print("error")
        return render(request = request, template_name = "video/list_video.html", context={'search_query':search_query})

@login_required()
def list_user_view_1(request):
    try:
        user_list = User.objects.order_by('id')
        # if len(user_list) > 0:
        #     page = request.GET.get('page', 1)
        #     paginator = Paginator(user_list, settings.PAGINATION_USER)
        #     try:
        #         users = paginator.page(page)
        #     except PageNotAnInteger:
        #         users = paginator.page(1)
        #     except EmptyPage:
        #         users = paginator.page(paginator.num_pages)
        #     except:
        #         pass
        is_getCoach = is_getMember = True
        return render(request = request, template_name = "users/list_user_1.html", context={'users': user_list, 'is_getCoach':is_getCoach, 'is_getMember':is_getMember})
    except:
        return render(request = request, template_name = "users/list_user_1.html")        


