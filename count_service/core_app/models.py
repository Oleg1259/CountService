from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100, db_column='Name')

    class Meta:
        db_table = 'category'
        managed = False


class Role(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        db_table = 'Role'
        managed = False


class Users(models.Model):
    role = models.ForeignKey(Role, on_delete=models.DO_NOTHING, db_column='role_id')
    login = models.CharField(max_length=100, unique=True)
    password = models.CharField(max_length=100)
    email = models.CharField(max_length=100, unique=True)
    telephone = models.CharField(max_length=50, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'Users'
        managed = False


class Products(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, db_column='category_id')
    developer = models.ForeignKey(Users, on_delete=models.CASCADE, db_column='developer_id')
    name = models.CharField(max_length=100, db_column='Name')
    description = models.TextField(db_column='Description')
    Created = models.DateTimeField(auto_now_add=True, db_column='Created')
    Updated = models.DateTimeField(auto_now=True, db_column='Updated')
    img_url = models.CharField(max_length=200, db_column='Img_url')

    class Meta:
        db_table = 'products'
        managed = False


class Tovars(models.Model):
    product = models.ForeignKey(Products, on_delete=models.CASCADE, db_column='product_id')
    price = models.FloatField(null=True, blank=True)
    file_path = models.CharField(max_length=200)
    name = models.CharField(max_length=100)

    class Meta:
        db_table = 'tovars'
        managed = False


class Tags(models.Model):
    name = models.CharField(max_length=100, unique=True, db_column='Name')

    class Meta:
        db_table = 'tags'
        managed = False


class TagsLink(models.Model):
    product = models.ForeignKey(Products, on_delete=models.CASCADE, db_column='product_id')
    tag = models.ForeignKey(Tags, on_delete=models.CASCADE, db_column='tag_id')

    class Meta:
        db_table = 'TagsLink'
        managed = False


class StatusOrder(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        db_table = 'StatusOrder'
        managed = False


class Order(models.Model):
    user = models.ForeignKey(Users, on_delete=models.CASCADE, db_column='id_user')
    tovar = models.ForeignKey(Tovars, on_delete=models.CASCADE, db_column='id_tovar')
    status = models.ForeignKey(StatusOrder, on_delete=models.CASCADE, db_column='id_status')

    class Meta:
        db_table = 'Orders'
        managed = False

